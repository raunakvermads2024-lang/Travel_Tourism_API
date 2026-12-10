"""Live Mappls search results. Results are returned to the visitor, not persisted."""

from __future__ import annotations

import os

import requests


def search_mappls_text(
    query: str,
    city: str = "",
    lat: float | None = None,
    lon: float | None = None,
) -> list[dict]:
    """Search Mappls places using the server-side static API key."""
    api_key = os.getenv("MAPPLS_API_KEY")
    if not api_key:
        return []

    params: dict[str, str | int] = {
        "query": " ".join(part for part in (query.strip(), city.strip(), "India") if part),
        "region": "IND",
        "access_token": api_key,
    }
    if lat is not None and lon is not None:
        params["location"] = f"{lat},{lon}"

    try:
        response = requests.get(
            "https://search.mappls.com/search/places/textsearch/json",
            params=params,
            timeout=(4, 12),
        )
        if response.status_code == 204:
            return []
        response.raise_for_status()
        locations = response.json().get("suggestedLocations", [])
        results = []
        for place in locations:
            name = place.get("placeName")
            if not name:
                continue
            eloc = place.get("eLoc") or name
            address = place.get("placeAddress") or ""
            results.append({
                "id": f"mappls-{eloc}",
                "place_id": eloc,
                "name": name,
                "city": city,
                "state": "",
                "kind": "tourist",
                "category": place.get("type") or "Place",
                "tags": place.get("keywords") or [],
                "address": address,
                "summary": address or "Mappls place search result",
                "photos": [],
                "reviewsPreview": [],
                "maps_url": f"https://mappls.com/{eloc}" if place.get("eLoc") else None,
                "source": "Mappls (live)",
            })
        return results[:12]
    except (requests.RequestException, ValueError, TypeError):
        return []
