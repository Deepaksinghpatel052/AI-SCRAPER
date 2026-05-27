# Limbu AI — Lead Scraper 🚀

Automatically finds businesses in Gwalior with weak GMB profiles,
scores them by opportunity strength, and generates a personalized Hindi pitch for each lead.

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
GOOGLE_PLACES_API_KEY=your_key_here
ANTHROPIC_API_KEY=your_key_here
```

**Get Google Places API key:**
- Visit https://console.cloud.google.com/
- Create a new project → Enable "Places API"
- Go to Credentials → Create API Key

**Get Anthropic API key:**
- Visit https://console.anthropic.com/

### 3. Customize search settings (`config/settings.py`)
- `LOCATION` / `LOCATION_LAT` / `LOCATION_LNG` — your city
- `SEARCH_CATEGORIES` — which business types to scan
- `RADIUS` — search radius in meters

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
| priority_score | Score 1–10 (higher = weaker GMB = better target) |
| name | Business name |
| weakness_summary | AI-identified GMB weaknesses (Hindi) |
| personalized_pitch | Custom Hindi opening line for this business |
| gmb_url | Direct Google Maps link |

---

## Scoring Logic

| Signal | Points |
|--------|--------|
| 0 reviews | +3 |
| < 10 reviews | +2 |
| < 20 reviews | +1 |
| No rating | +2 |
| Rating < 3.8 | +1 |
| No website | +1 |
| Review reply rate < 30% | +1 |
| < 3 photos | +1 |
| No social media | +1 |

**Score ≥ 7 → High Priority** 🔴

---

Made for Deepak Patel | Limbu AI Franchise | Gwalior, MP
