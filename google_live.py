"""Non-persistent Google Places supplement for interactive search requests."""

from __future__ import annotations

import os
from urllib.parse import quote

import requests

from search_engine import coordinate_distance_km


def _place_photo_url(photo: dict | None) -> str | None:
    name = (photo or {}).get("name")
    return f"/api/discovery/photo?name={quote(name, safe='/')}" if name else None


def search_google_text(query: str, city: str = "", lat: float | None = None,
                       lon: float | None = None, radius_km: int = 25) -> list[dict]:
    """Google Places API (New) text search. Google data is returned live, never stored."""
    api_key = os.getenv("GOOGLE_PLACES_API_KEY")
    if not api_key:
        return []
    field_mask = (
        "places.id,places.displayName,places.formattedAddress,places.location,places.types,"
        "places.rating,places.userRatingCount,places.websiteUri,places.googleMapsUri,places.nationalPhoneNumber,places.editorialSummary,"
        "places.regularOpeningHours,places.regularOpeningHours.openNow,places.priceLevel,places.photos,places.reviews"
    )
    body: dict = {"textQuery": f"{query} {city}".strip() + (" India" if "india" not in city.lower() else ""), "pageSize": 12}
    if lat is not None and lon is not None:
        body["locationBias"] = {"circle": {"center": {"latitude": lat, "longitude": lon}, "radius": min(max(radius_km, 1), 50) * 1000}}
    try:
        response = requests.post(
            "https://places.googleapis.com/v1/places:searchText",
            headers={"Content-Type": "application/json", "X-Goog-Api-Key": api_key, "X-Goog-FieldMask": field_mask},
            json=body, timeout=(4, 12),
        )
        response.raise_for_status()
        output = []
        for place in response.json().get("places", []):
            location = place.get("location") or {}
            place_lat, place_lon = location.get("latitude"), location.get("longitude")
            if place_lat is None or place_lon is None:
                continue
            distance = coordinate_distance_km(lat, lon, place_lat, place_lon) if lat is not None and lon is not None else None
            if distance is not None and distance > radius_km:
                continue
            photos = [_place_photo_url(photo) for photo in place.get("photos", [])[:5]]
            reviews = [{
                "name": (review.get("authorAttribution") or {}).get("displayName", "Google reviewer"),
                "rating": review.get("rating", 5),
                "date": review.get("relativePublishTimeDescription", "Google review"),
                "text": (review.get("text") or {}).get("text", ""),
            } for review in place.get("reviews", []) if (review.get("text") or {}).get("text")]
            output.append({
                "id": place.get("id"), "place_id": place.get("id"),
                "name": (place.get("displayName") or {}).get("text", "Place"),
                "city": city, "state": "", "kind": "restaurant" if any("restaurant" in t or "cafe" in t for t in place.get("types", [])) else "tourist",
                "category": ", ".join((place.get("types") or [])[:2]), "tags": place.get("types", [])[:4],
                "lat": place_lat, "lng": place_lon, "rating": place.get("rating", 0),
                "reviews": place.get("userRatingCount", 0), "photos": [photo for photo in photos if photo],
                "summary": (place.get("editorialSummary") or {}).get("text") or place.get("formattedAddress", "Google Places live result"),
                "address": place.get("formattedAddress"), "hours": " · ".join((place.get("regularOpeningHours") or {}).get("weekdayDescriptions", [])),
                "open_now": (place.get("regularOpeningHours") or {}).get("openNow"),
                "website": place.get("websiteUri"), "maps_url": place.get("googleMapsUri"), "phone": place.get("nationalPhoneNumber"),
                "price": {"PRICE_LEVEL_FREE":"Free","PRICE_LEVEL_INEXPENSIVE":"₹","PRICE_LEVEL_MODERATE":"₹₹","PRICE_LEVEL_EXPENSIVE":"₹₹₹","PRICE_LEVEL_VERY_EXPENSIVE":"₹₹₹₹"}.get(place.get("priceLevel"), ""), "reviewsPreview": reviews,
                "source": "Google Places (live)", "distance_km": round(distance, 2) if distance is not None else None,
            })
        return sorted(output, key=lambda item: item["distance_km"] if item["distance_km"] is not None else 1e9)
    except (requests.RequestException, ValueError, TypeError):
        return []


def get_google_place_details(place_id: str) -> dict | None:
    api_key = os.getenv("GOOGLE_PLACES_API_KEY")
    if not api_key or not place_id or "/" in place_id:
        return None
    fields = "id,displayName,formattedAddress,location,types,rating,userRatingCount,websiteUri,googleMapsUri,nationalPhoneNumber,regularOpeningHours,priceLevel,photos,reviews,editorialSummary"
    try:
        response = requests.get(
            f"https://places.googleapis.com/v1/places/{place_id}",
            headers={"X-Goog-Api-Key": api_key, "X-Goog-FieldMask": fields}, timeout=(4, 12),
        )
        response.raise_for_status()
        place = response.json()
        place["photoUrls"] = [_place_photo_url(photo) for photo in place.get("photos", [])[:8]]
        return place
    except (requests.RequestException, ValueError, TypeError):
        return None


def search_google_nearby(lat: float, lon: float, radius_km: int = 25) -> list[dict]:
    """Places API (New) Nearby Search for attractions, restaurants, and cafes."""
    api_key = os.getenv("GOOGLE_PLACES_API_KEY")
    if not api_key:
        return []
    field_mask = (
        "places.id,places.displayName,places.formattedAddress,places.location,places.types,"
        "places.rating,places.userRatingCount,places.websiteUri,places.googleMapsUri,"
        "places.nationalPhoneNumber,places.regularOpeningHours,places.priceLevel,places.photos,places.reviews"
    )
    try:
        response = requests.post(
            "https://places.googleapis.com/v1/places:searchNearby",
            headers={"Content-Type": "application/json", "X-Goog-Api-Key": api_key, "X-Goog-FieldMask": field_mask},
            json={
                "includedTypes": ["tourist_attraction", "restaurant", "cafe"],
                "maxResultCount": 20,
                "locationRestriction": {"circle": {"center": {"latitude": lat, "longitude": lon}, "radius": min(max(radius_km, 1), 50) * 1000}},
            }, timeout=(4, 12),
        )
        response.raise_for_status()
        output = []
        for place in response.json().get("places", []):
            location = place.get("location") or {}
            place_lat, place_lon = location.get("latitude"), location.get("longitude")
            if place_lat is None or place_lon is None:
                continue
            distance = coordinate_distance_km(lat, lon, place_lat, place_lon)
            hours = place.get("regularOpeningHours") or {}
            output.append({
                "id": place.get("id"), "place_id": place.get("id"),
                "name": (place.get("displayName") or {}).get("text", "Place"),
                "city": "", "state": "", "kind": "restaurant" if any("restaurant" in t or "cafe" in t for t in place.get("types", [])) else "tourist",
                "category": ", ".join((place.get("types") or [])[:2]), "tags": place.get("types", [])[:4],
                "lat": place_lat, "lng": place_lon, "rating": place.get("rating", 0),
                "reviews": place.get("userRatingCount", 0), "photos": [url for url in (_place_photo_url(photo) for photo in place.get("photos", [])[:5]) if url],
                "summary": place.get("formattedAddress", "Google Places nearby result"), "address": place.get("formattedAddress"),
                "hours": " · ".join(hours.get("weekdayDescriptions", [])), "open_now": hours.get("openNow"),
                "phone": place.get("nationalPhoneNumber"), "website": place.get("websiteUri"), "maps_url": place.get("googleMapsUri"),
                "price": {"PRICE_LEVEL_FREE":"Free","PRICE_LEVEL_INEXPENSIVE":"₹","PRICE_LEVEL_MODERATE":"₹₹","PRICE_LEVEL_EXPENSIVE":"₹₹₹","PRICE_LEVEL_VERY_EXPENSIVE":"₹₹₹₹"}.get(place.get("priceLevel"), ""),
                "reviewsPreview": [{"name": (r.get("authorAttribution") or {}).get("displayName", "Google reviewer"), "rating": r.get("rating", 5), "date": r.get("relativePublishTimeDescription", "Google review"), "text": (r.get("text") or {}).get("text", "")} for r in place.get("reviews", []) if (r.get("text") or {}).get("text")],
                "source": "Google Places (live)", "distance_km": round(distance, 2),
            })
        return sorted(output, key=lambda item: item["distance_km"])
    except (requests.RequestException, ValueError, TypeError):
        return []


def search_google_places(query: str, lat: float, lon: float, radius_km: float) -> list[dict]:
    """Fetch and return live Places results; callers must not persist/index them."""
    api_key = os.getenv("GOOGLE_PLACES_API_KEY")
    if not api_key:
        return []
    try:
        response = requests.post(
            "https://places.googleapis.com/v1/places:searchText",
            headers={
                "Content-Type": "application/json",
                "X-Goog-Api-Key": api_key,
                "X-Goog-FieldMask": (
                    "places.id,places.displayName,places.formattedAddress,places.location,"
                    "places.types,places.rating,places.userRatingCount,places.websiteUri,"
                    "places.googleMapsUri,places.regularOpeningHours.weekdayDescriptions"
                ),
            },
            json={
                "textQuery": f"{query} in India",
                "pageSize": 20,
                "locationBias": {
                    "circle": {
                        "center": {"latitude": lat, "longitude": lon},
                        "radius": min(radius_km * 1000, 50000),
                    }
                },
            },
            timeout=10,
        )
        response.raise_for_status()
        output = []
        for place in response.json().get("places", []):
            location = place.get("location") or {}
            place_lat = location.get("latitude")
            place_lon = location.get("longitude")
            if place_lat is None or place_lon is None:
                continue
            distance = coordinate_distance_km(lat, lon, place_lat, place_lon)
            if distance > radius_km:
                continue
            display_name = place.get("displayName") or {}
            hours = (place.get("regularOpeningHours") or {}).get("weekdayDescriptions") or []
            output.append({
                "place_id": place.get("id"),
                "name": display_name.get("text", "Place"),
                "address": place.get("formattedAddress"),
                "latitude": place_lat,
                "longitude": place_lon,
                "category_tags": place.get("types", []),
                "distance_km": round(distance, 2),
                "rating": place.get("rating"),
                "review_count": place.get("userRatingCount"),
                "opening_hours": " · ".join(hours) if hours else None,
                "website_url": place.get("websiteUri"),
                "maps_url": place.get("googleMapsUri"),
                "source": "Google Places",
            })
        return sorted(output, key=lambda item: item["distance_km"])
    except (requests.RequestException, ValueError, TypeError):
        return []
