"""
scraper_core.py
================
Core async lead generation pipeline.
Moved here from main.py so FastAPI can import and run it as a background task.
Each lead is yielded one at a time — caller decides what to do with it (save to CSV, push to SSE, etc.)
"""

import asyncio
import aiohttp

from scraper.places_api import PlacesAPI
from scraper.gmb_checker import GMBChecker
from scraper.social_checker import SocialChecker
from scraper.review_checker import ReviewChecker
from analyzer.llm_analyzer import LLMAnalyzer
from analyzer.scorer import Scorer
from analyzer.pitch_generator import PitchGenerator


async def process_single_lead(
    biz: dict,
    category: str,
    session: aiohttp.ClientSession,
    gmb_checker: GMBChecker,
    social_chk: SocialChecker,
    review_chk: ReviewChecker,
    analyzer: LLMAnalyzer,
    scorer: Scorer,
    pitch_gen: PitchGenerator,
) -> dict:
    """
    Fully process one business into a scored, pitched lead.
    All I/O steps run asynchronously using the shared session.
    """

    # Step 1: Extract GMB data already fetched by SerpAPI
    gmb_data = gmb_checker.check(biz["place_id"], existing_data=biz)

    # Step 2: Async scrape website for social media links
    social_data = await social_chk.check(session, gmb_data.get("website", ""))

    # Step 3: Analyze review reply rate
    raw_reviews = gmb_data.pop("raw_reviews", [])
    review_data = review_chk.check(biz["place_id"], raw_reviews=raw_reviews)

    # Merge all collected data into one lead dict
    lead = {**biz, **gmb_data, **social_data, **review_data, "category": category}

    # Step 4: LLM weakness analysis
    analysis = analyzer.analyze(lead)
    lead["weakness_summary"] = analysis.get("weakness", "")
    lead["lead_summary"]     = analysis.get("summary", "")

    # Step 5: Priority scoring
    score = scorer.score(lead)
    lead["priority_score"] = score
    lead["priority_label"] = scorer.priority_label(score)

    # Step 6: Personalized pitch generation
    lead["personalized_pitch"] = pitch_gen.generate(lead)

    return lead


async def lead_generator(
    location: str,
    location_lat: float,
    location_lng: float,
    radius: int,
    categories: list,
    max_results: int,
):
    """
    Async generator that yields one fully-processed lead at a time.
    Accepts all search parameters dynamically from the UI form.
    Deduplicates businesses that appear in multiple category searches.
    """
    # Initialize all pipeline components
    places_api  = PlacesAPI(lat=location_lat, lng=location_lng, max_results=max_results)
    gmb_checker = GMBChecker()
    social_chk  = SocialChecker()
    review_chk  = ReviewChecker()
    analyzer    = LLMAnalyzer()
    scorer      = Scorer()
    pitch_gen   = PitchGenerator()

    seen_place_ids = set()

    async with aiohttp.ClientSession() as session:
        for category in categories:
            businesses = await places_api.search(session, category, location, radius)

            for biz in businesses:
                if biz["place_id"] in seen_place_ids:
                    continue
                seen_place_ids.add(biz["place_id"])

                lead = await process_single_lead(
                    biz, category, session,
                    gmb_checker, social_chk, review_chk,
                    analyzer, scorer, pitch_gen,
                )

                yield lead
