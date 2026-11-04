import json
import anthropic
from analyzer.claude_utils import extract_text
from config.settings import ANTHROPIC_API_KEY, COMPANY_NAME, COMPANY_SERVICES


def _fmt(value, unit: str = "") -> str:
    """
    Render a tech-audit value for the prompt. None means TechChecker couldn't
    verify it (site unreachable/blocked) — show that plainly instead of the
    Python literal 'None', so Claude doesn't misread it as a confirmed False.
    """
    if value is None:
        return "Unknown (site unreachable/blocked)"
    return f"{value}{unit}"


class LLMAnalyzer:
    """
    Uses the Claude API to analyze a business's overall digital/technology
    presence and identify real problems the business currently has —
    problems an IT company could be hired to fix.
    """

    def __init__(self):
        self.client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    def analyze(self, lead: dict) -> dict:
        """
        Send business data to Claude and get back a list of concrete business
        problems (not just GMB listing issues) that point to an IT opportunity.

        Args:
            lead: Dictionary containing all collected business data.

        Returns:
            Dictionary with a 'weakness' key.
        """
        prompt = f"""
You are a business analyst working for {COMPANY_NAME}, an IT company that provides
{COMPANY_SERVICES}.

Below are details collected about a business's online/digital presence. Based on this,
identify 2-3 real, concrete problems this business currently has — things that are
actually hurting them (losing customers, look untrustworthy, wasting time on manual
work, etc.) — that {COMPANY_NAME} could realistically fix with an IT solution.
Do not just restate the raw data; explain the business impact.
Write in simple, clear English for the field sales representative.

Business Details:
- Name: {lead.get('name')}
- Category: {lead.get('category')}
- Rating: {lead.get('rating', 'N/A')}
- Total Reviews: {lead.get('total_reviews', 0)}
- Has Website: {lead.get('has_website', False)}
- Website Platform: {lead.get('website_platform', 'N/A')}
- Website Has SSL/HTTPS: {_fmt(lead.get('has_ssl'))}
- Website Mobile-Friendly: {_fmt(lead.get('is_mobile_friendly'))}
- Website Page Load Time: {_fmt(lead.get('page_load_ms'), ' ms')}
- Website Has Contact Form: {_fmt(lead.get('has_contact_form'))}
- Photo Count: {lead.get('photo_count', 0)}
- Social Media Presence: {lead.get('social_platforms_found', 'None')}
- GMB Hours Set: {lead.get('has_hours', False)}

If a field above is "Unknown", do not treat it as a weakness — only use signals
you can actually confirm.

Respond ONLY with a valid JSON object. No extra text or markdown:
{{
  "weakness": "2-3 concrete business problems and their impact, in simple English"
}}
"""

        try:
            message = self.client.messages.create(
                model="claude-sonnet-5",
                max_tokens=500,
                thinking={"type": "disabled"},  # simple structured output — no reasoning needed
                messages=[{"role": "user", "content": prompt}]
            )
            # Strip any accidental markdown code fences before parsing
            text = extract_text(message)
            text = text.replace("```json", "").replace("```", "").strip()
            return json.loads(text)

        except Exception as e:
            # Return safe fallback if Claude call fails
            return {
                "weakness": f"Analysis unavailable: {e}",
            }
