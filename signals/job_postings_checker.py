import difflib

import aiohttp

from config.settings import SERPAPI_KEY, JOB_POSTINGS_LIMIT


class JobPostingsChecker:
    """
    Finds a business's currently-open job postings via SerpAPI's Google Jobs
    engine, which aggregates Naukri, Indeed, LinkedIn, Glassdoor, and other
    job boards. Used to spot hiring signals that hint at an IT gap — e.g.
    hiring a "Social Media Executive" in-house (no marketing tool/agency),
    or a receptionist with no booking/CRM software behind them.

    Coverage depends on what Google has indexed, and most small local
    businesses won't have any postings on aggregated job boards at all —
    an empty result is the common, expected case, not a failure.
    """

    SERPAPI_URL = "https://serpapi.com/search"
    MATCH_THRESHOLD = 0.6  # fuzzy company-name match cutoff (0-1)

    async def check(self, session: aiohttp.ClientSession, business_name: str, location: str) -> list:
        """
        Search Google Jobs for this business and return postings whose
        listed company name plausibly matches the business.

        Args:
            session:       Shared aiohttp ClientSession.
            business_name: The business's name (from the GMB listing).
            location:      Search location (city/region).

        Returns:
            List of {title, company_name, description, via, posted_at} dicts,
            capped at JOB_POSTINGS_LIMIT. Empty list if nothing matches or
            the request fails.
        """
        if not business_name:
            return []

        params = {
            "engine":  "google_jobs",
            "q":       f"{business_name} {location}",
            "api_key": SERPAPI_KEY,
        }

        try:
            async with session.get(
                self.SERPAPI_URL, params=params,
                timeout=aiohttp.ClientTimeout(total=15),
            ) as response:
                data = await response.json()
        except Exception as e:
            print(f"  ⚠️  Google Jobs request failed: {e}")
            return []

        if "error" in data:
            return []

        postings = []
        for job in data.get("jobs_results", []):
            company = job.get("company_name", "")
            if not self._is_match(business_name, company):
                continue

            postings.append({
                "title":        job.get("title", ""),
                "company_name": company,
                "description":  job.get("description", "")[:500],
                "via":          job.get("via", ""),
                "posted_at":    job.get("detected_extensions", {}).get("posted_at", ""),
            })

        return postings[:JOB_POSTINGS_LIMIT]

    def _is_match(self, business_name: str, company_name: str) -> bool:
        """
        Fuzzy-match a Google Jobs result's company name against the business
        name — Google Jobs is a general search, not a company-scoped one, so
        results need filtering to avoid attributing unrelated postings.
        """
        if not company_name:
            return False

        a = business_name.strip().lower()
        b = company_name.strip().lower()

        if a in b or b in a:
            return True

        return difflib.SequenceMatcher(None, a, b).ratio() >= self.MATCH_THRESHOLD
