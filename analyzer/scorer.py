from config.settings import (
    MIN_REVIEWS_THRESHOLD,
    MIN_RATING_THRESHOLD,
)


class Scorer:
    """
    Assigns a priority score (1-10) to each lead based on GMB weakness signals.
    Higher score means weaker GMB profile = better sales opportunity for Limbu AI.
    Combines rule-based signals with LLM analysis for accurate prioritization.

    Thresholds:
      HIGH   >= 6  — weak GMB, easy target
      MEDIUM >= 3  — some weaknesses, worth pitching
      LOW    <  3  — already well-managed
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
            score += 3   # No reviews — critical weakness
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

        # --- Photo count (max 2 points) ---
        # Even businesses with good ratings often have very few photos
        photo_count = lead.get("photo_count", 0)
        if photo_count == 0:
            score += 2   # No photos — serious weakness
        elif photo_count < 5:
            score += 1   # Very few photos — room for improvement

        # --- Social media presence (1 point) ---
        if lead.get("social_media_count", 0) == 0:
            score += 1

        # --- LLM quality boost (max 2 points) ---
        # Claude's weakness analysis gives context that rule-based scoring misses
        weakness = lead.get("weakness_summary", "").lower()

        # Penalize if Claude flagged no review replies
        if any(w in weakness for w in ["reply", "जवाब", "response", "replies"]):
            score += 1

        # Penalize if Claude flagged poor content or engagement issues
        if any(w in weakness for w in ["photo", "फोटो", "content", "active", "engagement", "inactive"]):
            score += 1

        return min(score, 10)

    def priority_label(self, score: int) -> str:
        """
        Convert numeric score to a human-readable priority label.
        Lower thresholds ensure borderline leads are not missed.
        """
        if score >= 6:
            return "🔴 HIGH"
        elif score >= 3:
            return "🟡 MEDIUM"
        else:
            return "🟢 LOW"
