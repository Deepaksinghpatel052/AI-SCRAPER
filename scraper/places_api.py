import requests
from config.settings import SERPAPI_KEY, MAX_RESULTS_PER_CATEGORY


class PlacesAPI:
    """
    Fetches nearby businesses using SerpAPI's Google Maps search.
    Free tier provides 100 searches/month — no billing required.
    """

    SERPAPI_URL = "https://serpapi.com/search"

    def search(self, category: str, location: str, radius: int) -> list:
        """
        Search for businesses by category in a given location using SerpAPI.
        Returns a list of business dictionaries with GMB data included.
        """
        results = []

        params = {
            "engine":        "google_maps",
            "q":             f"{category} in {location}",
            "type":          "search",
            "api_key":       SERPAPI_KEY,
            "num":           MAX_RESULTS_PER_CATEGORY,
        }

        try:
            response = requests.get(self.SERPAPI_URL, params=params, timeout=15)
            data = response.json()
        except Exception as e:
            print(f"  ⚠️  SerpAPI request failed: {e}")
            return []

        if "error" in data:
            print(f"  ⚠️  SerpAPI Error: {data['error']}")
            return []

        for place in data.get("local_results", []):
            # Extract rating and review count
            rating        = place.get("rating", 0)
            total_reviews = place.get("reviews", 0)

            # Extract website if available
            website   = place.get("website", "")
            has_website = bool(website)

            # Extract phone
            phone     = place.get("phone", "")
            has_phone = bool(phone)

            # Extract hours status
            hours_info = place.get("hours", "")
            has_hours  = bool(hours_info)

            # Extract thumbnail count as proxy for photo presence
            thumbnail  = place.get("thumbnail", "")
            photo_count = 1 if thumbnail else 0

            # GMB direct link
            gmb_url = place.get("links", {}).get("directions", "")

            results.append({
                "place_id":      place.get("place_id", place.get("data_id", "")),
                "name":          place.get("title", ""),
                "address":       place.get("address", ""),
                "rating":        rating,
                "total_reviews": total_reviews,
                "has_website":   has_website,
                "website":       website,
                "has_phone":     has_phone,
                "phone":         phone,
                "has_hours":     has_hours,
                "photo_count":   photo_count,
                "gmb_url":       gmb_url,
                "types":         place.get("type", ""),
                "open_now":      place.get("open_state", "Unknown"),
                # SerpAPI includes reviews inline — pass to review checker
                "raw_reviews":   place.get("reviews_results", {}).get("reviews", []),
            })

        return results[:MAX_RESULTS_PER_CATEGORY]
