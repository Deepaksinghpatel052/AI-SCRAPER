"""
Limbu AI — Lead Scraper
========================
Entry point for the lead generation pipeline.

Pipeline:
  1. Fetch businesses from SerpAPI Google Maps search by category
  2. Extract GMB profile data (website, photos, hours, reviews) from results
  3. Analyze review reply rate
  4. Detect social media presence by scraping the business website
  5. Use Claude to identify weaknesses and generate a priority score
  6. Generate a personalized Hindi pitch for each lead
  7. Export all leads to a timestamped CSV file

Run:
  python main.py
"""

import os
from datetime import datetime

import pandas as pd

from analyzer.llm_analyzer import LLMAnalyzer
from analyzer.pitch_generator import PitchGenerator
from analyzer.scorer import Scorer
from config.settings import LOCATION, RADIUS, SEARCH_CATEGORIES
from scraper.gmb_checker import GMBChecker
from scraper.places_api import PlacesAPI
from scraper.review_checker import ReviewChecker
from scraper.social_checker import SocialChecker


def main():
    print("=" * 55)
    print("  Limbu AI — Lead Scraper")
    print("=" * 55)

    # Initialize all pipeline components
    places_api   = PlacesAPI()
    gmb_checker  = GMBChecker()
    social_chk   = SocialChecker()
    review_chk   = ReviewChecker()
    analyzer     = LLMAnalyzer()
    scorer       = Scorer()
    pitch_gen    = PitchGenerator()

    all_leads      = []
    seen_place_ids = set()  # Prevent duplicate entries across categories

    for category in SEARCH_CATEGORIES:
        print(f"\n🔍 Searching: {category} in {LOCATION}")
        businesses = places_api.search(category, LOCATION, RADIUS)
        print(f"   Found {len(businesses)} businesses")

        for biz in businesses:

            # Skip duplicates that appear in multiple category searches
            if biz["place_id"] in seen_place_ids:
                continue
            seen_place_ids.add(biz["place_id"])

            print(f"  ⏳ Processing: {biz['name']}")

            # Step 1: Extract GMB data (already collected by SerpAPI, no extra call needed)
            gmb_data = gmb_checker.check(biz["place_id"], existing_data=biz)

            # Step 2: Scrape website for social media links
            social_data = social_chk.check(gmb_data.get("website", ""))

            # Step 3: Analyze review reply rate using raw reviews from GMB data
            raw_reviews = gmb_data.pop("raw_reviews", [])
            review_data = review_chk.check(biz["place_id"], raw_reviews=raw_reviews)

            # Merge all data into a single lead dictionary
            lead = {
                **biz,
                **gmb_data,
                **social_data,
                **review_data,
                "category": category,
            }

            # Step 4: LLM analysis — identify weaknesses
            analysis = analyzer.analyze(lead)
            lead["weakness_summary"] = analysis.get("weakness", "")
            lead["lead_summary"]     = analysis.get("summary", "")

            # Step 5: Calculate priority score
            score = scorer.score(lead)
            lead["priority_score"] = score
            lead["priority_label"] = scorer.priority_label(score)

            # Step 6: Generate personalized opening pitch
            lead["personalized_pitch"] = pitch_gen.generate(lead)

            all_leads.append(lead)
            print(f"  ✅ {biz['name']} — Score: {score}/10  {scorer.priority_label(score)}")

    # Sort leads by priority score — highest (most urgent) first
    all_leads.sort(key=lambda x: x["priority_score"], reverse=True)

    # Build DataFrame and reorder columns for readability
    df = pd.DataFrame(all_leads)

    column_order = [
        "priority_label", "priority_score",
        "name", "category", "address",
        "rating", "total_reviews",
        "has_website", "website",
        "photo_count", "has_hours", "has_phone", "phone",
        "reviews_checked", "replies_found", "reply_rate", "has_reply",
        "social_media_count", "social_platforms_found",
        "facebook", "instagram", "youtube",
        "weakness_summary", "lead_summary", "personalized_pitch",
        "gmb_url", "types", "open_now",
    ]
    # Only include columns that exist in the DataFrame
    column_order = [c for c in column_order if c in df.columns]
    df = df[column_order]

    # Save output files
    os.makedirs("output", exist_ok=True)
    timestamp   = datetime.now().strftime("%Y%m%d_%H%M")
    output_file = f"output/leads_{timestamp}.csv"

    df.to_csv(output_file, index=False, encoding="utf-8-sig")
    df.to_csv("output/leads.csv", index=False, encoding="utf-8-sig")  # Always-latest copy

    # Print final summary
    print("\n" + "=" * 55)
    print(f"✅  Done! {len(all_leads)} unique leads processed.")
    print(f"📁  Saved to: {output_file}")
    print("\n🎯  Top 5 High-Priority Leads:")
    for lead in all_leads[:5]:
        print(f"   {lead['priority_label']}  {lead['name']}  (Score: {lead['priority_score']}/10)")
        print(f"        {lead.get('weakness_summary', '')[:80]}")
    print("=" * 55)


if __name__ == "__main__":
    main()
