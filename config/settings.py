import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# API Keys
SERPAPI_KEY = os.getenv("SERPAPI_KEY")
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")

# Target location coordinates (Gwalior, MP)
LOCATION = "Bhopal, Madhya Pradesh, India"
LOCATION_LAT = 23.2673
LOCATION_LNG = 77.4586

# Search radius in meters
RADIUS = 10000

# Business categories to search for leads
SEARCH_CATEGORIES = [
    "school",
    "coaching center",
    "restaurant",
    "Bars",
    "hotel",
    "salon",
    "clinic",
    "Car Garages & Mechanics",
    "Tours & Travels",
    "gym",
    "Bakers & Cake shops",
    "Yoga & Wellness",
    "Handyman Services",
    "Real Estate Agents",
]

# Thresholds for identifying weak GMB profiles
MIN_REVIEWS_THRESHOLD = 25       # Businesses with fewer reviews are weak targets
MIN_RATING_THRESHOLD = 3.8       # Businesses with lower rating need reputation help

# Maximum results to fetch per category
MAX_RESULTS_PER_CATEGORY = 20
