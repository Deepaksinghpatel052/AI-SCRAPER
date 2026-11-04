"""
IT Lead Scraper
================
Async entry point for the lead generation pipeline.

Finds businesses of any type with weak digital presence, identifies concrete
problems in their online presence, and generates a personalized English
IT-solution recommendation for each one — for an IT company's sales team.

Each lead is processed and written to CSV immediately after completion —
no need to wait for all results. Memory efficient for large datasets.

Pipeline per lead:
  1. Fetch businesses from SerpAPI (async)
  2. Extract GMB profile data from results
  3. Detect social media by scraping website (async)
  4. Audit website tech health — SSL, mobile-friendliness, speed, platform (async)
  5. Analyze review reply rate
  6. Claude identifies real business problems and scores the lead
  7. Claude generates a personalized English IT-solution recommendation
  8. Lead is written to CSV immediately (incremental save)

Run:
  python main.py
"""

import asyncio
import csv
import os
from datetime import datetime

import aiohttp

from analyzer.llm_analyzer import LLMAnalyzer
from analyzer.pitch_generator import PitchGenerator
from analyzer.scorer import Scorer
from config.settings import LOCATION, RADIUS, SEARCH_CATEGORIES
from scraper.gmb_checker import GMBChecker
from scraper.places_api import PlacesAPI
from scraper.review_checker import ReviewChecker
from scraper.social_checker import SocialChecker
from scraper.tech_checker import TechChecker


# CSV column order for the output file
CSV_COLUMNS = [
    "priority_label", "priority_score",
    "place_id", "name", "category", "address",
    "rating", "total_reviews",
    "has_website", "website",
    "has_ssl", "is_mobile_friendly", "website_platform",
    "page_load_ms", "has_contact_form",
    "photo_count", "has_phone", "phone",
    "social_media_count", "social_platforms_found",
    "weakness_summary", "personalized_solution",
    "types", "open_now",
]


def init_csv(filepath: str) -> None:
    """Create the output CSV file and write the header row."""
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS, extrasaction="ignore")
        writer.writeheader()


def append_lead_to_csv(filepath: str, lead: dict) -> None:
    """
    Append a single processed lead to the CSV file immediately.
    This is called right after each lead is processed — no buffering in memory.
    """
    with open(filepath, "a", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_COLUMNS, extrasaction="ignore")
        writer.writerow(lead)


async def process_lead(
    biz: dict,
    category: str,
    session: aiohttp.ClientSession,
    gmb_checker: GMBChecker,
    social_chk: SocialChecker,
    tech_chk: TechChecker,
    review_chk: ReviewChecker,
    analyzer: LLMAnalyzer,
    scorer: Scorer,
    pitch_gen: PitchGenerator,
) -> dict:
    """
    Async generator step — fully process a single business into a scored lead.
    All I/O operations (website scraping, LLM calls) run asynchronously.
    """

    # Step 1: Extract GMB data already collected from SerpAPI
    gmb_data = gmb_checker.check(biz["place_id"], existing_data=biz)

    # Step 2: Async scrape website for social media links
    social_data = await social_chk.check(session, gmb_data.get("website", ""))

    # Step 3: Async audit website for technical health (SSL, mobile, speed, platform)
    tech_data = await tech_chk.check(session, gmb_data.get("website", ""))

    # Step 4: Analyze review reply rate
    raw_reviews = gmb_data.pop("raw_reviews", [])
    review_data = review_chk.check(biz["place_id"], raw_reviews=raw_reviews)

    # Merge all collected data
    lead = {
        **biz,
        **gmb_data,
        **social_data,
        **tech_data,
        **review_data,
        "category": category,
    }

    # Step 5: LLM weakness analysis
    analysis = analyzer.analyze(lead)
    lead["weakness_summary"] = analysis.get("weakness", "")

    # Step 6: Priority scoring
    score = scorer.score(lead)
    lead["priority_score"] = score
    lead["priority_label"] = scorer.priority_label(score)

    # Step 7: Personalized solution generation
    lead["personalized_solution"] = pitch_gen.generate(lead)

    return lead


async def lead_generator(
    session: aiohttp.ClientSession,
    places_api: PlacesAPI,
    gmb_checker: GMBChecker,
    social_chk: SocialChecker,
    tech_chk: TechChecker,
    review_chk: ReviewChecker,
    analyzer: LLMAnalyzer,
    scorer: Scorer,
    pitch_gen: PitchGenerator,
):
    """
    Async generator that yields one fully-processed lead at a time.
    Fetches and processes leads category by category.
    Deduplicates businesses that appear in multiple category searches.
    """
    seen_place_ids = set()

    for category in SEARCH_CATEGORIES:
        print(f"\n🔍 Searching: {category} in {LOCATION}")

        # Fetch business list asynchronously
        businesses = await places_api.search(session, category, LOCATION, RADIUS)
        print(f"   Found {len(businesses)} businesses")

        for biz in businesses:

            # Skip duplicate businesses across categories
            if biz["place_id"] in seen_place_ids:
                continue
            seen_place_ids.add(biz["place_id"])

            print(f"  ⏳ Processing: {biz['name']}")

            # Process this lead fully before moving to the next
            lead = await process_lead(
                biz, category, session,
                gmb_checker, social_chk, tech_chk, review_chk,
                analyzer, scorer, pitch_gen,
            )

            # Yield the completed lead immediately — caller saves it to CSV right away
            yield lead


async def main():
    print("=" * 55)
    print("  IT Lead Scraper  (Async Mode)")
    print("=" * 55)

    # Initialize pipeline components
    places_api  = PlacesAPI()
    gmb_checker = GMBChecker()
    social_chk  = SocialChecker()
    tech_chk    = TechChecker()
    review_chk  = ReviewChecker()
    analyzer    = LLMAnalyzer()
    scorer      = Scorer()
    pitch_gen   = PitchGenerator()

    # Prepare output file paths
    os.makedirs("output", exist_ok=True)
    timestamp    = datetime.now().strftime("%Y%m%d_%H%M")
    output_file  = f"output/leads_{timestamp}.csv"
    latest_file  = "output/leads.csv"

    # Write CSV headers before processing starts
    init_csv(output_file)
    init_csv(latest_file)

    total_leads = 0

    # Use a single shared aiohttp session for all HTTP requests
    async with aiohttp.ClientSession() as session:

        async for lead in lead_generator(
            session, places_api, gmb_checker, social_chk, tech_chk,
            review_chk, analyzer, scorer, pitch_gen,
        ):
            # Save each lead to CSV immediately — no memory accumulation
            append_lead_to_csv(output_file, lead)
            append_lead_to_csv(latest_file, lead)

            total_leads += 1
            print(
                f"  ✅ [{total_leads}] {lead['name']} — "
                f"Score: {lead['priority_score']}/10  {lead['priority_label']}  "
                f"→ Saved to CSV"
            )

    print("\n" + "=" * 55)
    print(f"✅  Done! {total_leads} leads processed and saved.")
    print(f"📁  File: {output_file}")
    print("=" * 55)


if __name__ == "__main__":
    asyncio.run(main())
