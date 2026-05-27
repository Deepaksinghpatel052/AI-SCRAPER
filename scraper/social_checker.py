import requests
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
    Scrapes a business website to detect linked social media profiles.
    Falls back gracefully if the website is unreachable or missing.
    """

    HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; LimbuAI-Bot/1.0)"}

    def check(self, website_url: str) -> dict:
        """
        Visit the business website and scan all anchor tags for social media links.

        Args:
            website_url: The website URL from the GMB profile.

        Returns:
            Dictionary with a boolean per platform and a summary count.
        """
        # Initialize all platforms as not found
        result = {platform: False for platform in SOCIAL_PLATFORMS}
        result["social_media_count"]    = 0
        result["social_platforms_found"] = ""

        # Skip if no website is available
        if not website_url:
            return result

        try:
            response = requests.get(
                website_url, headers=self.HEADERS, timeout=8
            )
            soup = BeautifulSoup(response.text, "html.parser")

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
