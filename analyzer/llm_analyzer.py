import json
import anthropic
from config.settings import ANTHROPIC_API_KEY


class LLMAnalyzer:
    """
    Uses the Claude API to analyze a business's GMB weaknesses
    and generate a structured summary for the sales team.
    """

    def __init__(self):
        self.client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    def analyze(self, lead: dict) -> dict:
        """
        Send business data to Claude and get back:
        - A list of 2-3 GMB weaknesses (in Hindi for the sales rep)
        - A short lead quality summary

        Args:
            lead: Dictionary containing all collected business data.

        Returns:
            Dictionary with 'weakness' and 'summary' keys.
        """
        prompt = f"""
You are a sales analyst working for Limbu AI, an AI-powered Google My Business management tool.

Below are the GMB details for a business. Analyze them and return:
1. 2-3 main GMB weaknesses (write in simple Hindi for the field sales representative)
2. A short 1-2 line summary of how valuable this lead is

Business Details:
- Name: {lead.get('name')}
- Category: {lead.get('category')}
- Rating: {lead.get('rating', 'N/A')}
- Total Reviews: {lead.get('total_reviews', 0)}
- Has Website: {lead.get('has_website', False)}
- Photo Count: {lead.get('photo_count', 0)}
- Review Replies: {lead.get('replies_found', 0)} out of {lead.get('reviews_checked', 0)}
- Social Media: {lead.get('social_platforms_found', 'None')}
- GMB Hours Set: {lead.get('has_hours', False)}

Respond ONLY with a valid JSON object. No extra text or markdown:
{{
  "weakness": "2-3 weaknesses in simple Hindi",
  "summary": "1-2 line English summary of lead quality"
}}
"""

        try:
            message = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=400,
                messages=[{"role": "user", "content": prompt}]
            )
            # Strip any accidental markdown code fences before parsing
            text = message.content[0].text.strip()
            text = text.replace("```json", "").replace("```", "").strip()
            return json.loads(text)

        except Exception as e:
            # Return safe fallback if Claude call fails
            return {
                "weakness": "Analysis unavailable",
                "summary":  str(e)
            }
