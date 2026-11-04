import difflib
import re

import aiohttp
from bs4 import BeautifulSoup

from config.settings import SERPAPI_KEY

PLATFORM_DOMAINS = {
    "facebook":  "facebook.com",
    "instagram": "instagram.com",
    "youtube":   "youtube.com",
}

# "Share this page" widget links (common in website footers/headers) point at
# the *website*, not the business's own profile — e.g.
# facebook.com/share.php?u=<the site> or facebook.com/sharer/sharer.php?...
_SHARE_WIDGET_MARKERS = ("share.php", "sharer.php", "/sharer/", "share_channel", "dialog/share", "intent/tweet")

# A youtube.com link that isn't shaped like a channel URL (e.g. a /watch or
# /shorts link to one specific video) can't be resolved to a channel by
# YouTubeChecker — don't report it as a found channel.
_YOUTUBE_CHANNEL_MARKERS = ("/channel/", "/c/", "/user/", "/@")

HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; LeadScraperBot/1.0)"}


def _is_real_profile_link(platform: str, href_lower: str) -> bool:
    """Filter out share-widget links and non-channel YouTube video/shorts links."""
    if any(marker in href_lower for marker in _SHARE_WIDGET_MARKERS):
        return False
    if platform == "youtube" and not any(marker in href_lower for marker in _YOUTUBE_CHANNEL_MARKERS):
        return False
    return True


_STOPWORDS = {"the", "and", "for", "of", "in", "on", "at", "to", "a", "an", "restaurant", "cafe", "hotel", "shop", "store"}


def _slug_matches_business(business_name: str, url: str) -> bool:
    """
    A generic "site:facebook.com <name>" search can surface a third party's
    post that merely mentions the business, not its own page — only trust a
    search result whose profile slug plausibly IS the business. Requiring
    ALL significant name words (stopwords/generic category words excluded)
    to appear avoids single generic-word false matches like "restaurant"
    hitting an unrelated industry page.
    """
    slug_match = re.search(r"(?:facebook|instagram|youtube)\.com/(?:@)?([^/?#]+)", url, re.IGNORECASE)
    if not slug_match:
        return False

    slug = re.sub(r"[._-]", " ", slug_match.group(1)).strip().lower()
    name = business_name.strip().lower()
    if not slug or not name:
        return False

    name_words = [w for w in name.split() if len(w) > 2 and w not in _STOPWORDS]
    if name_words:
        return all(w in slug for w in name_words)

    # Nothing distinctive left to match on (very short/generic name) — fall
    # back to overall string similarity.
    return difflib.SequenceMatcher(None, name, slug).ratio() >= 0.4


class SocialURLResolver:
    """
    Finds a business's actual Facebook/Instagram/YouTube profile URLs.
    output/leads.csv only stores booleans (social_platforms_found), not the
    URLs themselves — this re-derives them: first from the business's
    website (same technique scraper/social_checker.py uses), falling back
    to a Google search (via SerpAPI) for whichever platforms weren't found
    there, or when there's no website at all.
    """

    async def resolve(self, session: aiohttp.ClientSession, business_name: str, website_url: str) -> dict:
        """
        Returns {"facebook": url_or_empty, "instagram": url_or_empty, "youtube": url_or_empty}.
        """
        result = {"facebook": "", "instagram": "", "youtube": ""}

        if website_url:
            found = await self._from_website(session, website_url)
            result.update({k: v for k, v in found.items() if v})

        missing = [platform for platform, url in result.items() if not url]
        if missing and business_name:
            found = await self._from_search(session, business_name, missing)
            result.update({k: v for k, v in found.items() if v})

        return result

    async def _from_website(self, session: aiohttp.ClientSession, website_url: str) -> dict:
        found = {}
        try:
            async with session.get(
                website_url, headers=HEADERS,
                timeout=aiohttp.ClientTimeout(total=10),
            ) as response:
                if response.status >= 400:
                    return found
                html = await response.text()

            soup = BeautifulSoup(html, "html.parser")
            for tag in soup.find_all("a", href=True):
                href = tag["href"]
                href_lower = href.lower()
                for platform, domain in PLATFORM_DOMAINS.items():
                    if domain in href_lower and not found.get(platform) and _is_real_profile_link(platform, href_lower):
                        found[platform] = href

        except Exception:
            pass

        return found

    async def _from_search(self, session: aiohttp.ClientSession, business_name: str, missing_platforms: list) -> dict:
        """Best-effort fallback: ask Google (via SerpAPI) for the business's profile pages."""
        found = {}
        for platform in missing_platforms:
            domain = PLATFORM_DOMAINS[platform]
            params = {
                "engine":  "google",
                "q":       f"site:{domain} {business_name}",
                "api_key": SERPAPI_KEY,
                "num":     3,
            }
            try:
                async with session.get(
                    "https://serpapi.com/search", params=params,
                    timeout=aiohttp.ClientTimeout(total=10),
                ) as response:
                    data = await response.json()
                for result in data.get("organic_results", []):
                    link = result.get("link", "")
                    if (
                        link
                        and _is_real_profile_link(platform, link.lower())
                        and _slug_matches_business(business_name, link)
                    ):
                        found[platform] = link
                        break
            except Exception:
                continue

        return found
