class ReviewChecker:
    """
    Analyzes review data returned by the Places Details API.
    Google returns a maximum of 5 recent reviews per place.
    Checks whether the business owner has replied to reviews.
    """

    def check(self, place_id: str, raw_reviews: list = None) -> dict:
        """
        Calculate review reply rate and extract latest review info.

        Args:
            place_id:    Google place ID (not used directly, kept for consistency).
            raw_reviews: List of review objects from Places Details API.

        Returns:
            Dictionary with reply stats and latest review details.
        """
        if not raw_reviews:
            return self._empty()

        reviews_checked = len(raw_reviews)

        # Count how many reviews have an owner response
        replies_found = sum(
            1 for review in raw_reviews if review.get("owner_response")
        )

        reply_rate = replies_found / reviews_checked if reviews_checked > 0 else 0.0

        # Extract the most recent review for context
        latest = raw_reviews[0] if raw_reviews else {}

        return {
            "reviews_checked":      reviews_checked,
            "replies_found":        replies_found,
            "reply_rate":           round(reply_rate, 2),
            "has_reply":            replies_found > 0,
            "latest_review_rating": latest.get("rating"),
            "latest_review_text":   latest.get("text", "")[:200],
        }

    def _empty(self) -> dict:
        """Return safe defaults when no reviews are available."""
        return {
            "reviews_checked":      0,
            "replies_found":        0,
            "reply_rate":           0.0,
            "has_reply":            False,
            "latest_review_rating": None,
            "latest_review_text":   "",
        }
