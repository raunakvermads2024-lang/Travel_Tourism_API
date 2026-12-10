"""Import tourist POIs from OSM across Indian states and union territories.

Optional providers:
  OPENAI_API_KEY       Embeddings and conservative structured enrichment
  GOOGLE_PLACES_API_KEY  Google Places text search enrichment

Example: python scripts/ingest_india.py --states Rajasthan Kerala --with-wikipedia
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
from sqlalchemy import func
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
load_dotenv(ROOT / ".env")

import models  # noqa: E402
from database import SessionLocal, engine  # noqa: E402
from migrations import ensure_sqlite_schema  # noqa: E402
from search_engine import coordinate_distance_km, embed_texts, text_for_destination  # noqa: E402

REGIONS = {
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh",
    "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka",
    "Kerala", "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya", "Mizoram",
    "Nagaland", "Odisha", "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu",
    "Telangana", "Tripura", "Uttar Pradesh", "Uttarakhand", "West Bengal",
    "Andaman and Nicobar Islands", "Chandigarh",
    "Dadra and Nagar Haveli and Daman and Diu", "Delhi", "Jammu and Kashmir",
    "Ladakh", "Lakshadweep", "Puducherry",
}
OVERPASS = [
    "https://overpass.private.coffee/api/interpreter",
    "https://overpass-api.de/api/interpreter",
    "https://maps.vk.com/osm/tools/overpass/api/interpreter",
]
HEADERS = {"User-Agent": "ExploreIndiaTourism/1.0 (destination data ingestion)"}


def clean(value: str | None) -> str | None:
    return re.sub(r"\s+", " ", value).strip() if value else None


def normalized_name(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "", value.lower())


def tags_for(element: dict) -> dict:
    return element.get("tags") or {}


def coordinates(element: dict) -> tuple[float, float] | None:
    if "lat" in element and "lon" in element:
        return float(element["lat"]), float(element["lon"])
    center = element.get("center") or {}
    if center.get("lat") is not None and center.get("lon") is not None:
        return float(center["lat"]), float(center["lon"])
    return None


def categories(tags: dict) -> list[str]:
    return sorted({
        clean(tags.get(key))
        for key in ("tourism", "historic", "natural", "leisure", "amenity", "landuse")
        if clean(tags.get(key))
    })


def wiki_summary(name: str, city: str, state: str) -> tuple[str | None, str | None]:
    try:
        response = requests.get(
            "https://en.wikipedia.org/w/api.php",
            params={
                "action": "query", "generator": "search",
                "gsrsearch": f'"{name}" {city} {state} India', "gsrlimit": 1,
                "prop": "extracts|info", "exintro": 1, "explaintext": 1,
                "inprop": "url", "format": "json",
            },
            headers=HEADERS,
            timeout=12,
        )
        response.raise_for_status()
        pages = response.json().get("query", {}).get("pages", {})
        if not pages:
            return None, None
        page = next(iter(pages.values()))
        title = page.get("title", "").lower()
        if name.lower() not in title and title not in name.lower():
            return None, None
        return clean(page.get("extract")), page.get("fullurl")
    except (requests.RequestException, ValueError, StopIteration):
        return None, None


def ai_enrichment(place: models.Destination, source_text: str) -> dict:
    api_key = os.getenv("OPENAI_API_KEY")
    if not api_key:
        return {}
    prompt = f"""Extract tourism details from the supplied source text for {place.name}.
Do not use outside knowledge and do not guess. Return JSON only. Unknown facts must be null.
Fields: best_months, ideal_time, average_duration_minutes, crowd_level,
wheelchair_accessible, parking_available, transport_options (array), local_tips (array of
at most 3 short items), vibe_tags (array). Do not make safety, permit, fee, opening-hours,
or travel-time claims unless the source explicitly states them.
Source text: {source_text[:5000]}"""
    try:
        response = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers={"Authorization": f"Bearer {api_key}"},
            json={
                "model": os.getenv("OPENAI_ENRICHMENT_MODEL", "gpt-4o-mini"),
                "response_format": {"type": "json_object"},
                "messages": [
                    {"role": "system", "content": "Extract only supported facts. Unknown means null."},
                    {"role": "user", "content": prompt},
                ],
                "temperature": 0,
            },
            timeout=25,
        )
        response.raise_for_status()
        return json.loads(response.json()["choices"][0]["message"]["content"])
    except (requests.RequestException, ValueError, KeyError, IndexError, TypeError):
        return {}


def merge_place(db, candidate: dict, enrich_wikipedia: bool, use_ai: bool) -> models.Destination | None:
    name = clean(candidate.get("name"))
    if not name or candidate.get("latitude") is None or candidate.get("longitude") is None:
        return None
    source_id = candidate.get("source_id")
    existing = db.query(models.Destination).filter_by(source_id=source_id).first() if source_id else None
    if existing is None:
        existing = db.query(models.Destination).filter(
            func.lower(models.Destination.name) == name.lower(),
            func.lower(models.Destination.city) == (candidate.get("city") or "").lower(),
        ).first()
    if existing is None:
        lat, lon = candidate["latitude"], candidate["longitude"]
        lat_delta = 0.15 / 110.574
        lon_delta = 0.15 / max(5.5, 111.320 * abs(math.cos(math.radians(lat))))
        nearby_rows = db.query(models.Destination).filter(
            models.Destination.latitude.between(lat - lat_delta, lat + lat_delta),
            models.Destination.longitude.between(lon - lon_delta, lon + lon_delta),
        ).limit(50).all()
        normalized_candidate = normalized_name(name)
        existing = next((row for row in nearby_rows
                         if normalized_name(row.name) == normalized_candidate
                         and coordinate_distance_km(lat, lon, row.latitude, row.longitude) <= 0.15), None)
    place = existing or models.Destination(
        name=name,
        city=clean(candidate.get("city")) or "",
        state=clean(candidate.get("state")) or "",
        country="India",
    )
    for field in (
        "district", "latitude", "longitude", "description", "famous_for", "opening_hours",
        "closed_days", "booking_url", "information_url", "wheelchair_accessible", "parking_available",
    ):
        value = candidate.get(field)
        if value is not None and (getattr(place, field, None) is None or field in {"latitude", "longitude"}):
            setattr(place, field, value)
    place.category_tags = json.dumps(sorted(set(
        json.loads(place.category_tags or "[]") + candidate.get("category_tags", [])
    )), ensure_ascii=False)
    source_name = candidate.get("source", "openstreetmap")
    sources = set((place.source or "").split("+")) - {"", "manual"}
    sources.add(source_name)
    place.source = "+".join(sorted(sources))
    place.source_id = place.source_id or source_id
    if candidate.get("entry_fee") is not None and not place.entry_fee:
        place.entry_fee = candidate["entry_fee"]
    fee_details = json.loads(place.fee_details or "{}")
    fee_details.update(candidate.get("fee_details") or {})
    place.fee_details = json.dumps({key: value for key, value in fee_details.items() if value is not None}, ensure_ascii=False)
    if candidate.get("rating"):
        place.rating = max(place.rating or 0, candidate["rating"])
        place.review_count = max(place.review_count or 0, candidate.get("review_count") or 0)
    if candidate.get("website") and not place.booking_url:
        place.booking_url = candidate["website"]

    if enrich_wikipedia or use_ai:
        excerpt, wiki_url = wiki_summary(place.name, place.city, place.state)
        if excerpt:
            place.description = excerpt
            place.famous_for = place.famous_for or "Wikipedia overview"
            place.information_url = wiki_url
        if use_ai and excerpt:
            enriched = ai_enrichment(place, excerpt)
            for field in ("best_months", "ideal_time", "average_duration_minutes", "crowd_level",
                          "wheelchair_accessible", "parking_available"):
                if enriched.get(field) is not None and getattr(place, field) is None:
                    setattr(place, field, enriched[field])
            for field in ("transport_options", "vibe_tags", "local_tips"):
                value = enriched.get(field)
                if value and not getattr(place, field):
                    setattr(place, field, json.dumps(value, ensure_ascii=False))

    if not place.description:
        place.description = place.famous_for or ", ".join(candidate.get("category_tags", [])) or None
    place.last_enriched_at = datetime.now(timezone.utc).isoformat()
    db.add(place)
    return place


def overpass_places(region: str) -> list[dict]:
    query = f"""
    [out:json][timeout:60];
    area["name"="{region}"]["boundary"="administrative"]["admin_level"~"4|5"]->.region;
    (
      nwr(area.region)["tourism"~"attraction|museum|viewpoint|artwork|theme_park|zoo|aquarium|gallery|camp_site|picnic_site"];
      nwr(area.region)["historic"];
      nwr(area.region)["leisure"~"park|garden|nature_reserve"];
      nwr(area.region)["natural"~"beach|hot_spring|peak|waterfall"];
      nwr(area.region)["amenity"="place_of_worship"];
      nwr(area.region)["amenity"~"restaurant|cafe"];
    );
    out center tags;
    """
    for url in OVERPASS:
        try:
            response = requests.post(url, data={"data": query}, headers=HEADERS, timeout=(10, 120))
            response.raise_for_status()
            return response.json().get("elements", [])
        except (requests.RequestException, ValueError) as exc:
            print(f"  {url} failed: {exc}")
            continue
    print(f"Overpass unavailable for {region}; skipping this region.")
    return []


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--states", nargs="+", help="Only ingest these state/UT names")
    parser.add_argument("--with-wikipedia", action="store_true", help="Fetch one Wikipedia overview per OSM result")
    parser.add_argument("--with-ai", action="store_true", help="Use OPENAI_API_KEY for conservative detail extraction")
    args = parser.parse_args()
    selected = args.states or sorted(REGIONS)
    unknown = set(selected) - REGIONS
    if unknown:
        parser.error("Unknown region name(s): " + ", ".join(sorted(unknown)))

    models.Base.metadata.create_all(bind=engine)
    ensure_sqlite_schema(engine)
    db = SessionLocal()
    created_or_updated = 0
    try:
        for region in selected:
            print(f"Fetching {region}...")
            raw = overpass_places(region)
            candidates = []
            for element in raw:
                tags = tags_for(element)
                point = coordinates(element)
                if not tags.get("name") or not point:
                    continue
                kind = element.get("type", "node")
                candidate_city = tags.get("addr:city") or tags.get("addr:town") or tags.get("addr:village") or region
                candidates.append({
                    "name": tags["name"], "city": candidate_city,
                    "district": tags.get("addr:district") or tags.get("addr:county"),
        # The containing administrative boundary is authoritative; address
        # tags often use abbreviations or spelling variants.
        "state": region,
                    "latitude": point[0], "longitude": point[1],
                    "description": tags.get("description"),
                    "famous_for": tags.get("tourism") or tags.get("historic") or tags.get("natural"),
                    "category_tags": categories(tags), "opening_hours": tags.get("opening_hours"),
                    "closed_days": tags.get("opening_hours:closed"),
                    "wheelchair_accessible": tags.get("wheelchair"),
                    "parking_available": tags.get("parking"),
                    "entry_fee": float(re.search(r"\d+(?:\.\d+)?", tags.get("charge", "")).group())
                        if re.search(r"\d+(?:\.\d+)?", tags.get("charge", "")) else None,
                    "fee_details": {"fee": tags.get("fee"), "charge": tags.get("charge")},
                    "booking_url": tags.get("website") or tags.get("contact:website"),
                    "source": "openstreetmap", "source_id": f"osm:{kind}:{element['id']}",
                })
            changed_places = []
            for candidate in candidates:
                place = merge_place(db, candidate, args.with_wikipedia, args.with_ai)
                if place is not None:
                    changed_places.append(place)
                    created_or_updated += 1
            db.flush()
            vectors, model_name = [], ""
            for offset in range(0, len(changed_places), 64):
                batch_vectors, model_name = embed_texts([
                    text_for_destination(place) for place in changed_places[offset:offset + 64]
                ])
                vectors.extend(batch_vectors)
            for place, vector in zip(changed_places, vectors):
                place.embedding = json.dumps(vector)
                place.embedding_model = model_name
            db.commit()
            print(f"  merged {len(candidates)} records; cumulative merges {created_or_updated}")
            time.sleep(1.0)
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
    print(f"Done. {created_or_updated} records processed across {len(selected)} regions.")


if __name__ == "__main__":
    main()
