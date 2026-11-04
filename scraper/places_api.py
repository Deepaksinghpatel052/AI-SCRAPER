import math
import aiohttp
from config.settings import (
    SERPAPI_KEY,
    MAX_RESULTS_PER_CATEGORY,
    LOCATION_LAT,
    LOCATION_LNG,
    GRID_SEARCH,
    GRID_STEP_KM,
    SEARCH_ZOOM,
    MAX_PAGES_PER_POINT,
    MAX_API_CALLS_PER_CATEGORY,
)


def _haversine_m(lat1, lng1, lat2, lng2) -> float:
    """Distance in meters between two lat/lng points."""
    r = 6371000
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp = math.radians(lat2 - lat1)
    dl = math.radians(lng2 - lng1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * r * math.asin(math.sqrt(a))


def _grid_points(lat: float, lng: float, radius_m: int, step_km: float) -> list:
    """
    Build a grid of search centres covering a circle of `radius_m` around (lat, lng).
    Points are sorted nearest-first, so if the API-call cap is hit, the dense
    city centre has already been covered.
    """
    radius_km = radius_m / 1000
    if radius_km <= step_km:
        return [(lat, lng)]

    lat_step = step_km / 111.32
    lng_step = step_km / (111.32 * math.cos(math.radians(lat)))
    n = int(math.ceil(radius_km / step_km))

    points = []
    for i in range(-n, n + 1):
        for j in range(-n, n + 1):
            p_lat = lat + i * lat_step
            p_lng = lng + j * lng_step
            if _haversine_m(lat, lng, p_lat, p_lng) <= radius_m:
                points.append((p_lat, p_lng))

    points.sort(key=lambda p: _haversine_m(lat, lng, p[0], p[1]))
    return points


class PlacesAPI:
    """
    Fetches nearby businesses using SerpAPI's Google Maps search.

    Google Maps returns 20 results per page and at most about 120 per query, so
    to get every business in the radius we:
      1. split the radius into a grid of search centres,
      2. page through results at each centre (start=0, 20, 40, ...),
      3. de-duplicate by place_id and drop anything outside the radius.
    """

    SERPAPI_URL = "https://serpapi.com/search"
    PAGE_SIZE = 20

    async def _fetch_page(self, session, query, lat, lng, start) -> list | None:
        params = {
            "engine":  "google_maps",
            "q":       query,
            "type":    "search",
            "ll":      f"@{lat},{lng},{SEARCH_ZOOM}z",
            "start":   start,
            "api_key": SERPAPI_KEY,
        }
        try:
            async with session.get(
                self.SERPAPI_URL, params=params, timeout=aiohttp.ClientTimeout(total=30)
            ) as response:
                data = await response.json()
        except Exception as e:
            print(f"  ⚠️  SerpAPI request failed: {e}")
            return None

        if "error" in data:
            # "Google hasn't returned any results" just means we ran past the last page
            if "hasn't returned any results" not in data["error"]:
                print(f"  ⚠️  SerpAPI Error: {data['error']}")
            return []

        return data.get("local_results", [])

    async def search(self, session: aiohttp.ClientSession, category: str, location: str, radius: int) -> list:
        """
        Async search for ALL businesses of a category within `radius` meters of
        LOCATION_LAT/LOCATION_LNG. Returns a list of business dicts with GMB data.
        """
        if GRID_SEARCH:
            points = _grid_points(LOCATION_LAT, LOCATION_LNG, radius, GRID_STEP_KM)
            query = category
        else:
            points = [(LOCATION_LAT, LOCATION_LNG)]
            query = f"{category} in {location}"

        print(f"   Grid: {len(points)} search point(s), up to {MAX_PAGES_PER_POINT} page(s) each "
              f"(API-call cap: {MAX_API_CALLS_PER_CATEGORY or 'none'})")

        seen = {}
        api_calls = 0

        for idx, (lat, lng) in enumerate(points, 1):
            for page in range(MAX_PAGES_PER_POINT):
                if MAX_API_CALLS_PER_CATEGORY and api_calls >= MAX_API_CALLS_PER_CATEGORY:
                    print(f"   ⛔ API-call cap reached ({api_calls}). Raise MAX_API_CALLS_PER_CATEGORY for more coverage.")
                    return self._finalise(seen)

                places = await self._fetch_page(session, query, lat, lng, page * self.PAGE_SIZE)
                api_calls += 1
                if not places:
                    break

                new_count = 0
                for place in places:
                    biz = self._parse(place)
                    pid = biz["place_id"]
                    if not pid or pid in seen:
                        continue
                    if GRID_SEARCH and biz["_lat"] is not None:
                        if _haversine_m(LOCATION_LAT, LOCATION_LNG, biz["_lat"], biz["_lng"]) > radius:
                            continue
                    seen[pid] = biz
                    new_count += 1

                print(f"   • point {idx}/{len(points)} page {page + 1}: "
                      f"{len(places)} results, {new_count} new (total {len(seen)})")

                # Last page reached
                if len(places) < self.PAGE_SIZE:
                    break
                # First page brought nothing new -> this area is already covered
                if page == 0 and new_count == 0:
                    break

                if MAX_RESULTS_PER_CATEGORY and len(seen) >= MAX_RESULTS_PER_CATEGORY:
                    return self._finalise(seen)

        print(f"   API calls used for '{category}': {api_calls}")
        return self._finalise(seen)

    @staticmethod
    def _finalise(seen: dict) -> list:
        results = list(seen.values())
        for r in results:
            r.pop("_lat", None)
            r.pop("_lng", None)
        if MAX_RESULTS_PER_CATEGORY:
            results = results[:MAX_RESULTS_PER_CATEGORY]
        return results

    @staticmethod
    def _parse(place: dict) -> dict:
        website    = place.get("website", "")
        phone      = place.get("phone", "")
        hours_info = place.get("hours", "") or place.get("operating_hours", "")
        thumbnail  = place.get("thumbnail", "")
        gps        = place.get("gps_coordinates") or {}

        return {
            "place_id":      place.get("place_id", place.get("data_id", "")),
            "name":          place.get("title", ""),
            "address":       place.get("address", ""),
            "rating":        place.get("rating", 0),
            "total_reviews": place.get("reviews", 0),
            "has_website":   bool(website),
            "website":       website,
            "has_phone":     bool(phone),
            "phone":         phone,
            "has_hours":     bool(hours_info),
            "photo_count":   1 if thumbnail else 0,
            "gmb_url":       place.get("links", {}).get("directions", ""),
            "types":         place.get("type", ""),
            "open_now":      place.get("open_state", "Unknown"),
            "raw_reviews":   place.get("reviews_results", {}).get("reviews", []),
            "_lat":          gps.get("latitude"),
            "_lng":          gps.get("longitude"),
        }
