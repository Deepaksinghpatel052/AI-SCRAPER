from config.settings import (
    MIN_REVIEWS_THRESHOLD,
    MIN_RATING_THRESHOLD,
    SLOW_PAGE_LOAD_MS,
)


class Scorer:
    """
    Assigns a priority score (1-10) to each lead based on digital-presence and
    technology weakness signals — reviews, ratings, and the health of their
    website (SSL, mobile-friendliness, speed). Higher score means more real
    problems an IT company could be hired to fix = better sales opportunity.
    """

    def score(self, lead: dict) -> int:
        """
        Calculate priority score by evaluating multiple digital health indicators.
        Each weak signal adds points; max possible score is capped at 10.
        """
        score = 0

        # --- Review count (max 2 points) ---
        total_reviews = lead.get("total_reviews", 0)
        if total_reviews == 0:
            score += 2   # No reviews at all — no online reputation
        elif total_reviews < MIN_REVIEWS_THRESHOLD:
            score += 1   # Below healthy threshold

        # --- Rating (max 1 point) ---
        rating = lead.get("rating", 0)
        if rating == 0 or rating < MIN_RATING_THRESHOLD:
            score += 1

        # --- Website health (max 3 points) ---
        if not lead.get("has_website"):
            score += 2   # No website at all — the single biggest IT opportunity
        else:
            # These only mean anything when a website actually exists, and only
            # count as weak when *confirmed* False — None means we couldn't
            # verify it (unreachable/blocked page) and should not be scored
            # either way.
            if lead.get("has_ssl") is False:
                score += 1   # No HTTPS — security risk, hurts SEO/trust
            if lead.get("is_mobile_friendly") is False:
                score += 1   # No viewport meta — broken on phones
            page_load_ms = lead.get("page_load_ms")
            if page_load_ms is not None and page_load_ms > SLOW_PAGE_LOAD_MS:
                score += 1   # Slow site — loses visitors

        # --- Social media presence (1 point) ---
        if lead.get("social_media_count", 0) == 0:
            score += 1

        # --- Photo count (1 point) ---
        if lead.get("photo_count", 0) < 3:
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
