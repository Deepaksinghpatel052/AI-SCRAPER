from config.settings import (
    MIN_REVIEWS_THRESHOLD,
    MIN_RATING_THRESHOLD,
    REPLY_RATE_THRESHOLD,
)


class Scorer:
    """
    Assigns a priority score (1–10) to each lead based on GMB weakness signals.
    Higher score means weaker GMB profile = better sales opportunity for Limbu AI.
    """

    def score(self, lead: dict) -> int:
        """
        Calculate priority score by evaluating multiple GMB health indicators.
        Each weak signal adds points; max possible score is capped at 10.
        """
        score = 0

        # --- Review count (max 3 points) ---
        total_reviews = lead.get("total_reviews", 0)
        if total_reviews == 0:
            score += 3   # No reviews at all — critical weakness
        elif total_reviews < 10:
            score += 2   # Very few reviews
        elif total_reviews < MIN_REVIEWS_THRESHOLD:
            score += 1   # Below healthy threshold

        # --- Rating (max 2 points) ---
        rating = lead.get("rating", 0)
        if rating == 0:
            score += 2   # No rating — completely inactive
        elif rating < MIN_RATING_THRESHOLD:
            score += 1   # Below acceptable rating

        # --- Website presence (1 point) ---
        if not lead.get("has_website"):
            score += 1

        # --- Review reply rate (1 point) ---
        if lead.get("reply_rate", 0) < REPLY_RATE_THRESHOLD:
            score += 1

        # --- Photo count (1 point) ---
        if lead.get("photo_count", 0) < 3:
            score += 1

        # --- Social media presence (1 point) ---
        if lead.get("social_media_count", 0) == 0:
            score += 1

        return min(score, 10)

    def priority_label(self, score: int) -> str:
        """Convert numeric score to a human-readable priority label."""
        if score >= 7:
            return "🔴 HIGH"
        elif score >= 4:
            return "🟡 MEDIUM"
        else:
            return "🟢 LOW"
