import aiohttp
from config.settings import SERPAPI_KEY


class PlacesAPI:
    """
    Fetches nearby businesses using SerpAPI's Google Maps search.
    Accepts lat/lng and max_results dynamically from the UI form.
    Free tier provides 100 searches/month — no billing required.
    """

    SERPAPI_URL = "https://serpapi.com/search"

    def __init__(self, lat: float, lng: float, max_results: int):
        self.lat         = lat
        self.lng         = lng
        self.max_results = max_results

    async def search(self, session: aiohttp.ClientSession, category: str, location: str, radius: int) -> list:
        """
        Async search for businesses by category using SerpAPI Google Maps engine.
        Uses the shared aiohttp session for connection pooling efficiency.
        """
        params = {
            "engine":  "google_maps",
            "q":       f"{category} in {location}",
            "ll":      f"@{self.lat},{self.lng},14z",
            "type":    "search",
            "api_key": SERPAPI_KEY,
            "num":     self.max_results,
        }

        try:
            async with session.get(
                self.SERPAPI_URL,
                params=params,
                timeout=aiohttp.ClientTimeout(total=15)
            ) as response:
                data = await response.json()
        except Exception as e:
            print(f"  SerpAPI request failed: {e}")
            return []

        if "error" in data:
            print(f"  SerpAPI Error: {data['error']}")
            return []

        results = []
        for place in data.get("local_results", []):
            website  = place.get("website", "")
            phone    = place.get("phone", "")
            thumbnail = place.get("thumbnail", "")

            results.append({
                "place_id":      place.get("place_id", place.get("data_id", "")),
                "name":          place.get("title", ""),
                "address":       place.get("address", ""),
                "rating":        place.get("rating", 0),
                "total_reviews": place.get("reviews", 0),
                "has_website":   bool(website),
                "website":       website,
                "has_phone":     bool(phone),
                "phone":         phone,
                "has_hours":     bool(place.get("hours", "")),
                "photo_count":   1 if thumbnail else 0,
                "gmb_url":       place.get("links", {}).get("directions", ""),
                "types":         place.get("type", ""),
                "open_now":      place.get("open_state", "Unknown"),
                "raw_reviews":   place.get("reviews_results", {}).get("reviews", []),
            })

        return results[:self.max_results]
