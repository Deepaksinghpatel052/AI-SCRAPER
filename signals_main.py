"""
Social & Hiring Signals — standalone add-on
=============================================
Separate from main.py — this is a second, independently runnable tool.
It reads the CSV main.py already produced and enriches each lead with
job-posting and recent-social-post signals: what they're hiring for, what
their recent posts suggest (promotions, issues, hiring, expansion), and
what IT opportunity that points to.

Writes to a NEW file (output/leads_signals.csv) — never touches leads.csv.

One-time setup (in addition to requirements.txt):
  playwright install chromium

Run:
  python signals_main.py
  python signals_main.py --input output/leads_20260918_0430.csv --limit 5
"""

import argparse
import asyncio
import csv
import os

import aiohttp

from config.settings import LOCATION, SIGNALS_INPUT_CSV
from signals.job_postings_checker import JobPostingsChecker
from signals.signal_summarizer import SignalSummarizer
from signals.social_post_scraper import SocialPostScraper
from signals.social_url_resolver import SocialURLResolver
from signals.youtube_checker import YouTubeChecker


# Appended to whatever columns the input CSV already has — this tool
# enriches leads.csv's columns, it doesn't replace them.
NEW_SIGNAL_COLUMNS = [
    "job_postings_found", "job_titles_found",
    "youtube_channel_found",
    "facebook_posts_found", "instagram_posts_found",
    "hiring_signal", "social_activity_summary", "inferred_it_opportunity",
]


def read_leads(input_path: str, limit: int = None):
    """Load rows + original column order from the leads CSV main.py produced."""
    with open(input_path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fieldnames = reader.fieldnames or []
        rows = list(reader)
    return (rows[:limit] if limit else rows), fieldnames


def build_output_columns(input_fieldnames: list) -> list:
    """Original columns, plus any new signal columns not already present (append-only)."""
    existing = set(input_fieldnames)
    return list(input_fieldnames) + [c for c in NEW_SIGNAL_COLUMNS if c not in existing]


def init_csv(filepath: str, columns: list) -> None:
    """Create the output CSV file and write the header row."""
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    with open(filepath, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()


def append_row(filepath: str, row: dict, columns: list) -> None:
    """Append a single enriched row immediately — crash-safe, same pattern as main.py."""
    with open(filepath, "a", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        writer.writerow(row)


async def process_row(
    row: dict,
    session: aiohttp.ClientSession,
    url_resolver: SocialURLResolver,
    job_checker: JobPostingsChecker,
    youtube_chk: YouTubeChecker,
    social_scraper: SocialPostScraper,
    summarizer: SignalSummarizer,
) -> dict:
    """Fully enrich a single lead row with job-posting and social-post signals."""
    name = row.get("name", "")
    website = row.get("website", "")

    # Step 1: resolve the business's actual FB/IG/YouTube profile URLs
    urls = await url_resolver.resolve(session, name, website)

    # Step 2: fetch raw signals from each source
    job_postings    = await job_checker.check(session, name, LOCATION)
    youtube_posts   = await youtube_chk.check(session, urls.get("youtube", ""))
    facebook_posts  = await social_scraper.get_facebook_posts(urls.get("facebook", ""))
    instagram_posts = await social_scraper.get_instagram_posts(urls.get("instagram", ""))

    # Step 3: summarize into a sales-usable verdict (blank fields where inconclusive)
    verdict = summarizer.summarize(name, job_postings, youtube_posts, facebook_posts, instagram_posts)

    # Keep every original column from leads.csv, adding the new signal
    # columns on top — this enriches the row, it doesn't replace it.
    return {
        **row,
        "job_postings_found": bool(job_postings),
        "job_titles_found": "; ".join(j.get("title", "") for j in job_postings),
        "youtube_channel_found": bool(urls.get("youtube")),
        "facebook_posts_found": bool(facebook_posts),
        "instagram_posts_found": bool(instagram_posts),
        **verdict,
    }


async def main():
    parser = argparse.ArgumentParser(description="Enrich leads with job-posting and social-post signals.")
    parser.add_argument("--input", default=SIGNALS_INPUT_CSV, help="Path to the leads CSV produced by main.py")
    parser.add_argument("--limit", type=int, default=None, help="Only process the first N rows (useful for testing)")
    args = parser.parse_args()

    print("=" * 55)
    print("  Social & Hiring Signals  (standalone add-on)")
    print("=" * 55)

    if not os.path.exists(args.input):
        print(f"❌  Input file not found: {args.input}")
        print("    Run main.py first, or pass --input <path>.")
        return

    leads, input_fieldnames = read_leads(args.input, args.limit)
    print(f"Loaded {len(leads)} leads from {args.input}")

    columns = build_output_columns(input_fieldnames)

    url_resolver   = SocialURLResolver()
    job_checker    = JobPostingsChecker()
    youtube_chk    = YouTubeChecker()
    social_scraper = SocialPostScraper()
    summarizer     = SignalSummarizer()

    output_file = "output/leads_signals.csv"
    init_csv(output_file, columns)

    total = 0
    browser_ready = False
    try:
        await social_scraper.start()
        browser_ready = True
    except Exception as e:
        # Playwright's browser binary missing/undownloadable shouldn't block
        # everything else — job postings, YouTube, and the summarizer don't
        # need a browser at all. Facebook/Instagram posts just stay empty.
        print(f"⚠️  Facebook/Instagram scraper unavailable: {e}")
        print("    Continuing without it — job postings, YouTube, and summaries will still run.")
        print("    Run 'playwright install chromium' to enable it, then re-run.")

    try:
        async with aiohttp.ClientSession() as session:
            for row in leads:
                print(f"  ⏳ Processing: {row.get('name', '?')}")
                result = await process_row(
                    row, session, url_resolver, job_checker,
                    youtube_chk, social_scraper, summarizer,
                )
                append_row(output_file, result, columns)
                total += 1
                print(f"  ✅ [{total}] {result['name']} — saved to {output_file}")
    finally:
        if browser_ready:
            await social_scraper.close()

    print("\n" + "=" * 55)
    print(f"✅  Done! {total} leads enriched.")
    print(f"📁  File: {output_file}")
    print("=" * 55)


if __name__ == "__main__":
    asyncio.run(main())
