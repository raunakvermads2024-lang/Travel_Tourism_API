"""Embedding and ranking helpers for the SQLite destination search."""

from __future__ import annotations

import hashlib
import json
import math
import os
import re
from functools import lru_cache
from typing import Any

import requests

EMBEDDING_DIMENSIONS = 384
LOCAL_MODEL = "local-hash-v1"
SYNONYMS = {
    "garden": {"garden", "gardens", "park", "parks", "botanical", "flower", "flowers"},
    "peaceful": {"peaceful", "quiet", "calm", "serene", "tranquil", "solitude"},
    "sunset": {"sunset", "sunrise", "golden", "dusk", "viewpoint", "scenic"},
    "couple": {"couple", "couples", "romantic", "date", "partner"},
    "beach": {"beach", "coast", "shore", "sea", "seaside", "island"},
    "wildlife": {"wildlife", "sanctuary", "national", "park", "bird", "birds", "safari"},
    "spiritual": {"spiritual", "temple", "mosque", "church", "gurudwara", "pilgrimage", "ashram"},
    "heritage": {"heritage", "historic", "history", "monument", "fort", "palace", "museum"},
    "trek": {"trek", "trekking", "hike", "hiking", "trail", "mountain"},
}


def _tokens(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", (text or "").lower())
    expanded = set(words)
    original = set(words)
    for group in SYNONYMS.values():
        if original.intersection(group):
            expanded.update(group)
    return sorted(expanded)


@lru_cache(maxsize=2048)
def _local_embedding(text: str) -> list[float]:
    """Stable, dependency-free vector fallback; use a real encoder when configured."""
    vector = [0.0] * EMBEDDING_DIMENSIONS
    tokens = _tokens(text)
    features = tokens + [f"{left}_{right}" for left, right in zip(tokens, tokens[1:])]
    for feature in features:
        digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
        number = int.from_bytes(digest, "big")
        index = number % EMBEDDING_DIMENSIONS
        vector[index] += 1.0 if (number >> 8) & 1 else -1.0
    norm = math.sqrt(sum(value * value for value in vector))
    return [value / norm for value in vector] if norm else vector


@lru_cache(maxsize=1)
def _sentence_model():
    try:
        from sentence_transformers import SentenceTransformer

        return SentenceTransformer(os.getenv("SENTENCE_TRANSFORMER_MODEL", "all-MiniLM-L6-v2"))
    except Exception:
        return None


def embed_text(text: str) -> tuple[list[float], str]:
    """Return an embedding and its model name, preferring configured real encoders."""
    vectors, model_name = embed_texts([text])
    return vectors[0], model_name


def embed_texts(texts: list[str]) -> tuple[list[list[float]], str]:
    """Embed a batch in one provider request when possible."""
    if not texts:
        return [], LOCAL_MODEL
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        try:
            response = requests.post(
                "https://api.openai.com/v1/embeddings",
                headers={"Authorization": f"Bearer {api_key}"},
                json={
                    "model": "text-embedding-3-small",
                    "input": [(text or "")[:8000] for text in texts],
                },
                timeout=12,
            )
            response.raise_for_status()
            rows = sorted(response.json()["data"], key=lambda row: row["index"])
            vectors = [[float(value) for value in row["embedding"]] for row in rows]
            if len(vectors) == len(texts):
                return vectors, "text-embedding-3-small"
        except (requests.RequestException, KeyError, IndexError, TypeError, ValueError):
            pass

    model = _sentence_model()
    if model is not None:
        try:
            values = model.encode(texts, normalize_embeddings=True).tolist()
            vectors = [[float(value) for value in row] for row in values]
            if len(vectors) == len(texts):
                return vectors, os.getenv(
                "SENTENCE_TRANSFORMER_MODEL", "all-MiniLM-L6-v2"
                )
        except Exception:
            pass
    return [_local_embedding(text) for text in texts], LOCAL_MODEL


def text_for_destination(place: Any) -> str:
    fields = [
        place.name,
        place.city,
        place.district,
        place.state,
        place.description,
        place.famous_for,
        place.category_tags,
        place.vibe_tags,
        place.local_tips,
    ]
    return " ".join(str(value) for value in fields if value)


def parse_json(value: str | None, fallback: Any = None) -> Any:
    if not value:
        return fallback
    try:
        return json.loads(value)
    except (TypeError, json.JSONDecodeError):
        return fallback


def cosine_similarity(left: list[float], right: list[float]) -> float:
    if not left or len(left) != len(right):
        return 0.0
    dot = sum(a * b for a, b in zip(left, right))
    left_norm = math.sqrt(sum(a * a for a in left))
    right_norm = math.sqrt(sum(b * b for b in right))
    if not left_norm or not right_norm:
        return 0.0
    return max(-1.0, min(1.0, dot / (left_norm * right_norm)))


def semantic_score(
    query: str, query_vector: list[float], query_model: str, place: Any
) -> float:
    stored = parse_json(place.embedding, [])
    model = place.embedding_model or ""
    if stored and len(stored) == len(query_vector) and model == query_model:
        return (cosine_similarity(query_vector, stored) + 1.0) / 2.0

    # Keep rankings meaningful if the query and stored vectors came from
    # different providers (for example, API access was temporarily unavailable).
    candidate_vector = _local_embedding(text_for_destination(place))
    query_local = _local_embedding(query)
    return (cosine_similarity(query_local, candidate_vector) + 1.0) / 2.0


def coordinate_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    earth_radius_km = 6371.0088
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    delta_phi = math.radians(lat2 - lat1)
    delta_lambda = math.radians(lon2 - lon1)
    value = math.sin(delta_phi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(
        delta_lambda / 2
    ) ** 2
    return earth_radius_km * 2 * math.atan2(math.sqrt(value), math.sqrt(max(0.0, 1 - value)))


def serialize_destination(place: Any, distance_km: float | None, score: float) -> dict[str, Any]:
    return {
        "id": place.id,
        "name": place.name,
        "city": place.city,
        "district": place.district,
        "state": place.state,
        "country": place.country,
        "latitude": place.latitude,
        "longitude": place.longitude,
        "address": ", ".join(filter(None, [place.district, place.city, place.state, place.country])),
        "description": place.description,
        "famous_for": place.famous_for,
        "category_tags": parse_json(place.category_tags, []),
        "distance_km": round(distance_km, 2) if distance_km is not None else None,
        "estimated_travel_minutes": round((distance_km or 0) / 30 * 60) if distance_km is not None else None,
        "entry_fee": place.entry_fee or 0,
        "fee_details": parse_json(place.fee_details, {}),
        "opening_hours": place.opening_hours,
        "closed_days": place.closed_days,
        "booking_url": place.booking_url,
        "information_url": place.information_url,
        "best_months": place.best_months,
        "ideal_time": place.ideal_time,
        "average_duration_minutes": place.average_duration_minutes,
        "crowd_level": place.crowd_level,
        "railway_station": place.railway_station,
        "airport": place.airport,
        "transport_options": parse_json(place.transport_options, []),
        "wheelchair_accessible": place.wheelchair_accessible,
        "parking_available": place.parking_available,
        "vibe_tags": parse_json(place.vibe_tags, []),
        "nearby_itinerary": parse_json(place.nearby_itinerary, []),
        "local_tips": parse_json(place.local_tips, []),
        "rating": place.rating or 0,
        "review_count": place.review_count or 0,
        "score": round(score, 4),
        "source": place.source,
    }
