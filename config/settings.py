import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# API Keys
SERPAPI_KEY = os.getenv("SERPAPI_KEY")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")
YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY")  # only needed for signals_main.py

# Your company info — used to brand the AI-generated analysis & pitch.
# TODO: set these to your actual IT company name / rep name / services.
COMPANY_NAME     = os.getenv("COMPANY_NAME", "Your IT Company")
SALES_REP_NAME   = os.getenv("SALES_REP_NAME", "Deepak Patel")
COMPANY_SERVICES = os.getenv(
    "COMPANY_SERVICES",
    "website development, mobile apps, digital marketing, automation & custom software",
)

# Target location coordinates (Gwalior, MP)
LOCATION = "Gwalior, MP"
LOCATION_LAT = 26.238941
LOCATION_LNG = 78.184644

# Search radius in meters
RADIUS = 30000

# Business categories to search for leads
SEARCH_CATEGORIES = [
    "Interior Designers"
]

# Thresholds for identifying businesses with weak digital presence
MIN_REVIEWS_THRESHOLD = 25       # Businesses with fewer reviews are weak targets
MIN_RATING_THRESHOLD = 3.8       # Businesses with lower rating need reputation help
SLOW_PAGE_LOAD_MS = 3000         # Websites slower than this need a technical fix

# Maximum results to fetch per category (0 = no limit, fetch everything in RADIUS)
MAX_RESULTS_PER_CATEGORY = 0

# --- Radius coverage (SerpAPI Google Maps returns 20/page, ~120 max per query) ---
# GRID_SEARCH splits RADIUS into a grid of search centres so all businesses are found.
GRID_SEARCH = True
GRID_STEP_KM = 10                 # distance between grid points (smaller = more thorough, more API calls)
SEARCH_ZOOM = 13                  # Google Maps zoom at each grid point (13 ≈ 10 km view)
MAX_PAGES_PER_POINT = 6           # 6 pages x 20 = 120 results per point (Google's limit)
MAX_API_CALLS_PER_CATEGORY = 100  # safety cap on SerpAPI usage per category (0 = unlimited)

# --- signals_main.py settings (separate, optional add-on — see signals/) ---
SIGNALS_INPUT_CSV  = "output/leads.csv"
JOB_POSTINGS_LIMIT = 10
SOCIAL_POSTS_LIMIT = 10
SOCIAL_SCRAPE_DELAY_SECONDS = 3   # politeness delay between FB/IG profile visits
