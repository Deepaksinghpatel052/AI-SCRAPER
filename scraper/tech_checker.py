import time
import aiohttp
from bs4 import BeautifulSoup


# Signatures used to fingerprint what a website is built on.
# Matched against the raw (lowercased) HTML.
PLATFORM_SIGNATURES = {
    "WordPress":   ["wp-content", "wp-includes"],
    "Wix":         ["wix.com", "wixstatic.com"],
    "Squarespace": ["squarespace.com", "static1.squarespace.com"],
    "Shopify":     ["cdn.shopify.com", "shopify.com"],
    "Webflow":     ["webflow.com", "assets-global.website-files.com"],
}


class TechChecker:
    """
    Async scraper that audits a business website for technical health signals
    relevant to IT services: SSL, mobile-friendliness, platform, page speed,
    and lead-capture ability (contact form).
    Falls back gracefully if the website is unreachable, missing, or blocked.
    """

    HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; LeadScraperBot/1.0)"}

    async def check(self, session: aiohttp.ClientSession, website_url: str) -> dict:
        """
        Async visit the business website and inspect it for technical problems
        an IT company could be hired to fix.

        Args:
            session:     Shared aiohttp ClientSession.
            website_url: The website URL from the GMB profile.

        Returns:
            Dictionary with has_ssl, is_mobile_friendly, website_platform,
            page_load_ms, and has_contact_form. Fields we couldn't verify with
            confidence (unreachable, or blocked by a bot/WAF challenge page)
            are left as None rather than guessed as True/False.
        """
        result = self._empty()

        # No website at all — nothing to audit (handled separately as its own weakness)
        if not website_url:
            return result

        try:
            start = time.monotonic()
            async with session.get(
                website_url,
                headers=self.HEADERS,
                timeout=aiohttp.ClientTimeout(total=10),
                allow_redirects=True,
            ) as response:
                result["page_load_ms"] = int((time.monotonic() - start) * 1000)

                # A non-2xx/3xx response (bot-block page, 404, 5xx, WAF
                # challenge, etc.) is NOT the real site — a 403 challenge page
                # can still complete a valid TLS handshake, which would
                # otherwise make us report has_ssl=True off a page that isn't
                # actually theirs. Don't trust anything read from it; leave
                # every other field unknown rather than guessing.
                if response.status >= 400:
                    result["website_platform"] = f"Blocked / Unreachable (HTTP {response.status})"
                    return result

                html = await response.text()
                # Check the *final* URL after redirects — a site that redirects
                # http -> https is fine; one that doesn't, isn't.
                result["has_ssl"] = str(response.url).lower().startswith("https://")

            html_lower = html.lower()
            soup = BeautifulSoup(html, "html.parser")

            result["is_mobile_friendly"] = soup.find("meta", attrs={"name": "viewport"}) is not None
            result["has_contact_form"] = soup.find("form") is not None

            for platform, signatures in PLATFORM_SIGNATURES.items():
                if any(sig in html_lower for sig in signatures):
                    result["website_platform"] = platform
                    break
            else:
                result["website_platform"] = "Custom / Unknown"

        except Exception:
            # Silently skip — website may be down, blocked, or timed out.
            # A failed fetch is itself a signal (unreliable hosting) but we
            # keep the "unknown" defaults rather than guessing.
            pass

        return result

    def _empty(self) -> dict:
        """
        Return safe defaults when no website is available, it's unreachable,
        or we couldn't confidently verify it. `None` means "unknown" (written
        as a blank cell in the CSV) — distinct from a confirmed False.
        """
        return {
            "has_ssl":            None,
            "is_mobile_friendly": None,
            "website_platform":   "N/A",
            "page_load_ms":       None,
            "has_contact_form":   None,
        }
