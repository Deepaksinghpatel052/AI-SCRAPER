import aiohttp
from bs4 import BeautifulSoup


# Social platforms to look for in website anchor tags
SOCIAL_PLATFORMS = {
    "facebook":  "facebook.com",
    "instagram": "instagram.com",
    "youtube":   "youtube.com",
    "twitter":   "twitter.com",
    "linkedin":  "linkedin.com",
}


class SocialChecker:
    """
    Async scraper that visits a business website to detect linked social media profiles.
    Falls back gracefully if the website is unreachable or missing.
    """

    HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; LimbuAI-Bot/1.0)"}

    async def check(self, session: aiohttp.ClientSession, website_url: str) -> dict:
        """
        Async visit the business website and scan all anchor tags for social media links.
        Uses the shared aiohttp session for efficient connection reuse.

        Args:
            session:     Shared aiohttp ClientSession.
            website_url: The website URL from the GMB profile.

        Returns:
            Dictionary with a boolean per platform and a summary count.
        """
        # Initialize all platforms as not found
        result = {platform: False for platform in SOCIAL_PLATFORMS}
        result["social_media_count"]     = 0
        result["social_platforms_found"] = ""

        # Skip if no website available
        if not website_url:
            return result

        try:
            async with session.get(
                website_url,
                headers=self.HEADERS,
                timeout=aiohttp.ClientTimeout(total=8)
            ) as response:
                html = await response.text()

            soup = BeautifulSoup(html, "html.parser")
            found = []

            for tag in soup.find_all("a", href=True):
                href = tag["href"].lower()
                for platform, domain in SOCIAL_PLATFORMS.items():
                    if domain in href and platform not in found:
                        result[platform] = True
                        found.append(platform)

            result["social_media_count"]     = len(found)
            result["social_platforms_found"] = ", ".join(found) if found else "None"

        except Exception:
            # Silently skip — website may be down or blocked
            pass

        return result
