import anthropic
from analyzer.claude_utils import extract_text
from config.settings import ANTHROPIC_API_KEY, COMPANY_NAME, COMPANY_SERVICES

# Strings Claude sometimes returns for "nothing to recommend" — normalize all
# of these to a genuinely blank CSV cell.
_BLANK_VALUES = {"", "none", "n/a", "na", "null", '""', "''"}

# Example solution labels to anchor Claude's answer to concrete, sellable
# services rather than vague advice. Not an exhaustive/enforced list — the
# model may use another concise label if it fits the data better.
SOLUTION_CATALOG = [
    "New Website",
    "Website Redesign",
    "CRM System",
    "CMS (content management system)",
    "Booking / Management Software",
    "Digital Marketing / SEO",
    "Mobile App",
    "Cloud Hosting Migration",
    "Online Payment Integration",
    "SSL / Website Security Fix",
]


class PitchGenerator:
    """
    Recommends which specific IT solution(s), from our service catalog, best
    fit a business's identified problems — an internal note for the sales
    team to act on, not a customer-facing script.
    """

    def __init__(self):
        self.client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    def generate(self, lead: dict) -> str:
        """
        Use Claude to recommend concrete IT solution(s) for this business,
        based strictly on the data collected. Returns an empty string when
        the data doesn't support a confident recommendation — better to leave
        it blank than to guess, since this is used as an internal input for
        further steps.

        Args:
            lead: Dictionary containing all collected and analyzed business data.

        Returns:
            A short comma-separated list of solution labels with a brief
            reason each (e.g. "Website Redesign (site is outdated)"), or "".
        """
        catalog = ", ".join(SOLUTION_CATALOG)

        prompt = f"""
You are an IT solutions analyst for {COMPANY_NAME}, which offers: {COMPANY_SERVICES}.

Based on the business profile below, recommend which specific IT solution(s) we could
sell this business. Prefer a concise label from this catalog when it fits:
{catalog}
— or a different similarly concise label if none of those fit exactly.

Rules:
- Base every recommendation strictly on the data given below. Do not guess or invent
  problems that aren't supported by the data.
- Any field marked "Unknown" could not be verified — do not use it as evidence.
- If the data is inconclusive, or you cannot confidently recommend anything, respond
  with an empty string. An empty answer is the correct answer when unsure.
- Keep it short: 1-3 solution labels, comma-separated, each followed by a 3-6 word
  reason in parentheses. Example: "Website Redesign (site is outdated), CRM System (no lead tracking)"
- No greetings, no customer-facing pitch language, no Hindi — this is an internal note.

Business Details:
- Name: {lead.get('name')}
- Category: {lead.get('category')}
- Has Website: {lead.get('has_website', False)}
- Website Platform: {lead.get('website_platform', 'N/A')}
- SSL/HTTPS: {self._fmt(lead.get('has_ssl'))}
- Mobile-Friendly: {self._fmt(lead.get('is_mobile_friendly'))}
- Page Load Time: {self._fmt(lead.get('page_load_ms'), ' ms')}
- Has Contact Form: {self._fmt(lead.get('has_contact_form'))}
- Identified Problem: {lead.get('weakness_summary', '')}

Respond with ONLY the recommendation text (or an empty string). No labels, no extra formatting.
"""

        try:
            message = self.client.messages.create(
                model="claude-sonnet-5",
                max_tokens=200,
                thinking={"type": "disabled"},  # simple structured output — no reasoning needed
                messages=[{"role": "user", "content": prompt}]
            )
            text = extract_text(message)
            if text.lower() in _BLANK_VALUES:
                return ""
            return text

        except Exception:
            # If we can't call the model, we have no basis for a recommendation —
            # leave it blank rather than guessing.
            return ""

    @staticmethod
    def _fmt(value, unit: str = "") -> str:
        """Render a tech-audit value; None means TechChecker couldn't verify it."""
        if value is None:
            return "Unknown (site unreachable/blocked)"
        return f"{value}{unit}"
