import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# API Keys
SERPAPI_KEY = os.getenv("SERPAPI_KEY")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")

# Target location coordinates (Gwalior, MP)
LOCATION = "Gwalior, Madhya Pradesh, India"
LOCATION_LAT = 26.2183
LOCATION_LNG = 78.1828

# Search radius in meters
RADIUS = 5000

# Business categories to search for leads
SEARCH_CATEGORIES = [
    "school",
    "coaching center",
    "restaurant",
    "hotel",
    "salon",
    "clinic",
    "gym",
]

# Thresholds for identifying weak GMB profiles
MIN_REVIEWS_THRESHOLD = 20       # Businesses with fewer reviews are weak targets
MIN_RATING_THRESHOLD = 3.8       # Businesses with lower rating need reputation help
REPLY_RATE_THRESHOLD = 0.3       # Less than 30% reply rate = poor review management

# Maximum results to fetch per category
MAX_RESULTS_PER_CATEGORY = 20
