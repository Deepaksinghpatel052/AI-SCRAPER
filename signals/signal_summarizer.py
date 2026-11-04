import json

import anthropic

from analyzer.claude_utils import extract_text
from config.settings import ANTHROPIC_API_KEY, COMPANY_NAME, COMPANY_SERVICES

_BLANK_VALUES = {"", "none", "n/a", "na", "null"}


class SignalSummarizer:
    """
    Turns raw job postings + recent social posts into a sales-usable verdict:
    what they're hiring for, what their recent activity suggests, and what
    IT opportunity (if any) that points to.

    Same rule as PitchGenerator.personalized_solution: an empty field is the
    correct answer when the data doesn't support a confident read — never
    guess just to fill the field in.
    """

    def __init__(self):
        self.client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    def summarize(
        self,
        business_name: str,
        job_postings: list,
        youtube_posts: list,
        facebook_posts: list,
        instagram_posts: list,
    ) -> dict:
        """
        Args:
            business_name:    The business's name.
            job_postings:     [{title, description, ...}] from JobPostingsChecker.
            youtube_posts:    [{title, description, ...}] from YouTubeChecker.
            facebook_posts:   [{text}] from SocialPostScraper.
            instagram_posts:  [{text}] from SocialPostScraper.

        Returns:
            {"hiring_signal": str, "social_activity_summary": str, "inferred_it_opportunity": str}
            — each blank when there's nothing conclusive to say.
        """
        empty = {"hiring_signal": "", "social_activity_summary": "", "inferred_it_opportunity": ""}

        if not any([job_postings, youtube_posts, facebook_posts, instagram_posts]):
            return empty

        jobs_text = "\n".join(
            f"- {j.get('title', '')}: {j.get('description', '')[:200]}" for j in job_postings
        ) or "None found"

        post_lines = []
        post_lines += [f"- (YouTube) {v.get('title', '')}: {v.get('description', '')[:150]}" for v in youtube_posts]
        post_lines += [f"- (Facebook) {p.get('text', '')[:200]}" for p in facebook_posts]
        post_lines += [f"- (Instagram) {p.get('text', '')[:200]}" for p in instagram_posts]
        posts_text = "\n".join(post_lines) or "None found"

        prompt = f"""
You are an IT solutions analyst for {COMPANY_NAME}, which offers: {COMPANY_SERVICES}.

Business: {business_name}

Recent job postings:
{jobs_text}

Recent social media posts / videos:
{posts_text}

Based ONLY on the above, answer these three questions. If the data doesn't clearly
support an answer, use an empty string for that field — do not guess or invent
something that isn't backed by the data above.

1. hiring_signal: What is this business currently hiring for, and what does that role
   imply about a gap they haven't filled with software/tooling yet (e.g. hiring a
   receptionist but no booking software; hiring a marketing role in-house instead of
   using automation)? Empty if there are no job postings.
2. social_activity_summary: What themes show up in their recent posts/videos —
   promotions, service issues or complaints, hiring announcements, expansion/new
   branch, closures, etc.? Empty if there's nothing to summarize.
3. inferred_it_opportunity: Based on the above two, one concrete IT solution angle
   worth pitching (e.g. "Booking / Management Software", "CRM System",
   "Digital Marketing / SEO"), or empty if nothing concrete stands out.

Respond ONLY with a valid JSON object, no markdown:
{{
  "hiring_signal": "...",
  "social_activity_summary": "...",
  "inferred_it_opportunity": "..."
}}
"""

        try:
            message = self.client.messages.create(
                model="claude-sonnet-5",
                max_tokens=500,
                thinking={"type": "disabled"},  # simple structured output — no reasoning needed
                messages=[{"role": "user", "content": prompt}],
            )
            text = extract_text(message)
            text = text.replace("```json", "").replace("```", "").strip()
            result = json.loads(text)
            return {
                "hiring_signal":           self._clean(result.get("hiring_signal", "")),
                "social_activity_summary": self._clean(result.get("social_activity_summary", "")),
                "inferred_it_opportunity": self._clean(result.get("inferred_it_opportunity", "")),
            }
        except Exception:
            # No basis for a verdict if the call/parse failed — leave it blank.
            return empty

    @staticmethod
    def _clean(value: str) -> str:
        if not value or value.strip().lower() in _BLANK_VALUES:
            return ""
        return value.strip()
