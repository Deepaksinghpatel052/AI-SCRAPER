class GMBChecker:
    """
    With SerpAPI, GMB details are already returned in the search results.
    This class acts as a passthrough — no additional API call needed.
    Data was already extracted in PlacesAPI.search() and stored in the lead dict.
    """

    def check(self, place_id: str, existing_data: dict = None) -> dict:
        """
        Return existing GMB data already collected from SerpAPI.
        Falls back to empty values if no data is available.
        """
        if existing_data:
            return {
                "website":     existing_data.get("website", ""),
                "phone":       existing_data.get("phone", ""),
                "has_website": existing_data.get("has_website", False),
                "has_phone":   existing_data.get("has_phone", False),
                "photo_count": existing_data.get("photo_count", 0),
                "has_hours":   existing_data.get("has_hours", False),
                "gmb_url":     existing_data.get("gmb_url", ""),
                "raw_reviews": existing_data.pop("raw_reviews", []),
            }
        return self._empty()

    def _empty(self) -> dict:
        """Return safe empty result when no data is available."""
        return {
            "website":     "",
            "phone":       "",
            "has_website": False,
            "has_phone":   False,
            "photo_count": 0,
            "has_hours":   False,
            "gmb_url":     "",
            "raw_reviews": [],
        }
