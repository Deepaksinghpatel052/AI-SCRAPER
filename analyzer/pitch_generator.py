import anthropic
from config.settings import ANTHROPIC_API_KEY


class PitchGenerator:
    """
    Generates a personalized Hindi opening pitch line for each business,
    tailored to their specific GMB weaknesses.
    """

    def __init__(self):
        self.client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)

    def generate(self, lead: dict) -> str:
        """
        Use Claude to write a personalized opening line for the sales rep.
        The pitch is in Hindi, references the specific business, and creates
        curiosity without revealing the full solution upfront.

        Args:
            lead: Dictionary containing all collected and analyzed business data.

        Returns:
            A 2-3 sentence Hindi opening pitch string.
        """
        prompt = f"""
You are Deepak Patel, a sales representative for Limbu AI — an AI-powered Google My Business management tool.

Write a personalized opening line in simple Hindi that you would use during a phone call or walk-in visit to this business.

Requirements:
- Mention the business name naturally
- Reference their specific weakness (reviews, no website, no replies, etc.)
- Create curiosity — do NOT reveal the solution yet
- Keep it to 2-3 sentences maximum
- Friendly and professional tone

Business Details:
- Name: {lead.get('name')}
- Rating: {lead.get('rating', 'N/A')}
- Total Reviews: {lead.get('total_reviews', 0)}
- Has Website: {'Yes' if lead.get('has_website') else 'No'}
- Review Replies: {lead.get('replies_found', 0)} out of {lead.get('reviews_checked', 0)} reviews
- Identified Weakness: {lead.get('weakness_summary', '')}

Return ONLY the opening pitch text. No labels, no formatting.
"""

        try:
            message = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=200,
                messages=[{"role": "user", "content": prompt}]
            )
            return message.content[0].text.strip()

        except Exception:
            # Fallback pitch if Claude call fails
            return (
                f"Namaste sir, main Deepak Patel bol raha hoon Limbu AI se. "
                f"Maine {lead.get('name', 'aapke business')} ka Google page dekha — "
                f"ek zaroori cheez dikhani thi jo seedha aapki business pe asar karti hai."
            )
