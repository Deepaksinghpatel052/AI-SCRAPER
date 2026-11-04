# IT Lead Scraper 🚀

Automatically finds businesses of any type with a weak digital presence,
scores them by opportunity strength, and generates a personalized English
IT-solution recommendation for each lead — built for an IT company's sales team.

---

## Setup

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure API keys
Copy the example env file and add your keys:
```bash
cp .env.example .env
```

Edit `.env`:
```
SERPAPI_KEY=your_serpapi_key_here
ANTHROPIC_API_KEY=your_anthropic_api_key_here

# Optional — brand the AI-generated pitch as your own company
COMPANY_NAME=Your IT Company
SALES_REP_NAME=Your Name
COMPANY_SERVICES=website development, mobile apps, digital marketing, automation & custom software
```

**Get a SerpAPI key:**
- Visit https://serpapi.com/ — free tier gives 100 searches/month

**Get an Anthropic API key:**
- Visit https://console.anthropic.com/

### 3. Customize search settings (`config/settings.py`)
- `LOCATION` / `LOCATION_LAT` / `LOCATION_LNG` — your target city
- `SEARCH_CATEGORIES` — which business types to scan
- `RADIUS` — search radius in meters
- `COMPANY_NAME` / `SALES_REP_NAME` / `COMPANY_SERVICES` — used in the AI pitch (or set via `.env`)

---

## Run

```bash
python main.py
```

---

## Output

Results are saved to `output/leads_YYYYMMDD_HHMM.csv` and `output/leads.csv`.

| Column | Description |
|--------|-------------|
| priority_label | 🔴 HIGH / 🟡 MEDIUM / 🟢 LOW |
| priority_score | Score 1–10 (higher = more digital problems = better target) |
| name | Business name |
| has_ssl / is_mobile_friendly / website_platform / page_load_ms | Technical audit of the business website |
| weakness_summary | AI-identified business problems, and their impact (English) |
| personalized_solution | Recommended IT solution(s) for this business, or blank if inconclusive |

---

## Scoring Logic

| Signal | Points |
|--------|--------|
| 0 reviews | +2 |
| < 25 reviews | +1 |
| No rating, or rating < 3.8 | +1 |
| No website | +2 |
| Website has no SSL/HTTPS | +1 |
| Website not mobile-friendly | +1 |
| Website loads slower than 3s | +1 |
| No social media presence | +1 |
| < 3 photos | +1 |

(The 3 website-health signals only apply when a website exists — a missing
website scores its own +2 directly.)

**Score ≥ 7 → High Priority** 🔴

---

## Social & Hiring Signals (optional, standalone add-on)

A second, independent tool — `signals_main.py` — separate from `main.py`.
It reads the CSV `main.py` already produced and digs into each business's
recent hiring/social activity to find behavioral signals: what they're
hiring for, and what their recent posts suggest (promotions, service
issues, expansion, hiring). It never touches `leads.csv`; it writes a new
file, `output/leads_signals.csv`.

### Extra setup (on top of the main setup above)

```bash
pip install -r requirements.txt      # now also installs playwright
playwright install chromium          # one-time browser download for the FB/IG scraper
```

Add to `.env`:
```
YOUTUBE_API_KEY=your_youtube_data_api_v3_key_here
```
Free from https://console.cloud.google.com/ — enable "YouTube Data API v3",
then create an API key under Credentials.

### Run

```bash
python signals_main.py
python signals_main.py --input output/leads_20260918_0430.csv --limit 5   # test on a few rows first
```

### ⚠️ Known limitations — read before relying on this

- **Instagram/Facebook scraping is unauthenticated and best-effort.** It's
  against both platforms' Terms of Service, reads only what's visible
  without logging in, and does no evasion (no proxy rotation, no CAPTCHA
  bypass) — if a page blocks it, it returns nothing rather than escalating.
  Instagram in particular usually shows very few (or zero) posts to a
  logged-out visitor. Facebook Pages tend to work better. Expect partial or
  empty results for a meaningful share of leads, and expect the scraper's
  selectors to need occasional updates when either site changes its markup.
- **Job-postings coverage** depends on what Google Jobs has indexed
  (Naukri/Indeed/LinkedIn/Glassdoor); most small local businesses simply
  won't have any postings there — an empty result is expected, not a bug.
- **Social profile URLs are resolved automatically** (from the business's
  website, or a Google search fallback) and matched against the business
  name to filter out unrelated results — but a business's *own* website
  occasionally links to the wrong social profile (a template default,
  a copy-paste mistake), which no matching logic can catch.
- Every field is left **blank** rather than guessed when the data doesn't
  support a confident conclusion — same rule as `personalized_solution`.

### Output (`output/leads_signals.csv`)

Every column from the input `leads.csv` is carried over as-is, with these
new columns appended:

| Column | Description |
|--------|-------------|
| `job_postings_found` / `job_titles_found` | Whether matching job postings were found, and their titles |
| `youtube_channel_found` | Whether a resolvable YouTube channel was found |
| `facebook_posts_found` / `instagram_posts_found` | Whether any posts were readable (see limitations above) |
| `hiring_signal` | What they're hiring for and the IT gap it implies, or blank |
| `social_activity_summary` | Themes from recent posts/videos, or blank |
| `inferred_it_opportunity` | Concrete solution angle suggested by the above, or blank |

---

Made for Deepak Patel
