
from fastapi import FastAPI, Depends, HTTPException, Request, Form, Query, Body
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import RedirectResponse, Response
from sqlalchemy.orm import Session
from sqlalchemy import func, or_, text as sql_text
from dotenv import load_dotenv
from pathlib import Path
from datetime import datetime, timezone
import os
import base64
import hashlib
import hmac
import secrets
import uuid
import re
from pydantic import BaseModel
from starlette.middleware.base import BaseHTTPMiddleware
from sqlalchemy.exc import IntegrityError

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")

import models
import schemas
from database import BASE_DIR, engine, get_db
from migrations import ensure_sqlite_schema
from google_live import get_google_place_details, search_google_nearby, search_google_places, search_google_text
from mappls_live import search_mappls_text
from free_photos import find_commons_photo, find_commons_photos
from search_engine import (
    coordinate_distance_km,
    embed_text,
    parse_json,
    semantic_score,
    serialize_destination,
    text_for_destination,
)

import requests
import json
import math
import time

# Create database tables
models.Base.metadata.create_all(bind=engine)
ensure_sqlite_schema(engine)


# Create FastAPI application
app = FastAPI(
    title="Travel and Tourism Information API",
    description="Explore tourist destinations in India",
    version="1.0"
)


class SignedSessionMiddleware(BaseHTTPMiddleware):
    """Small signed, expiring cookie session using only Python's standard library."""

    cookie_name = "explore_india_session"
    max_age = 14 * 24 * 60 * 60

    def __init__(self, app, secret_key: str, secure: bool = False):
        super().__init__(app)
        self.secret_key = secret_key.encode("utf-8")
        self.secure = secure

    @staticmethod
    def _b64(value: bytes) -> str:
        return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")

    def _encode(self, session: dict) -> str:
        payload = self._b64(json.dumps({"session": session, "exp": int(datetime.now(timezone.utc).timestamp()) + self.max_age}, separators=(",", ":")).encode("utf-8"))
        signature = hmac.new(self.secret_key, payload.encode("ascii"), hashlib.sha256).digest()
        return f"{payload}.{self._b64(signature)}"

    def _decode(self, token: str | None) -> dict:
        if not token or "." not in token:
            return {}
        payload, supplied_signature = token.rsplit(".", 1)
        expected = self._b64(hmac.new(self.secret_key, payload.encode("ascii"), hashlib.sha256).digest())
        if not hmac.compare_digest(supplied_signature, expected):
            return {}
        try:
            raw = base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4))
            data = json.loads(raw)
            if data.get("exp", 0) < int(datetime.now(timezone.utc).timestamp()):
                return {}
            return data.get("session") if isinstance(data.get("session"), dict) else {}
        except (ValueError, TypeError, json.JSONDecodeError):
            return {}

    async def dispatch(self, request: Request, call_next):
        token = request.cookies.get(self.cookie_name)
        request.scope["session"] = self._decode(token)
        response = await call_next(request)
        session = request.scope["session"]
        if session:
            response.set_cookie(
                self.cookie_name, self._encode(session), max_age=self.max_age,
                httponly=True, secure=self.secure, samesite="lax", path="/",
            )
        elif token:
            response.delete_cookie(self.cookie_name, path="/", secure=self.secure, httponly=True, samesite="lax")
        return response


app.add_middleware(
    SignedSessionMiddleware,
    secret_key=os.getenv("SESSION_SECRET", "local-development-change-this-secret"),
    secure=os.getenv("COOKIE_SECURE", "true" if os.getenv("VERCEL") else "false").lower() == "true",
)

INDIAN_REGIONS = sorted({
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar", "Chhattisgarh",
    "Goa", "Gujarat", "Haryana", "Himachal Pradesh", "Jharkhand", "Karnataka",
    "Kerala", "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya", "Mizoram",
    "Nagaland", "Odisha", "Punjab", "Rajasthan", "Sikkim", "Tamil Nadu",
    "Telangana", "Tripura", "Uttar Pradesh", "Uttarakhand", "West Bengal",
    "Andaman and Nicobar Islands", "Chandigarh",
    "Dadra and Nagar Haveli and Daman and Diu", "Delhi", "Jammu and Kashmir",
    "Ladakh", "Lakshadweep", "Puducherry",
})

# Used only when the public geocoder is unreachable. Coordinates are city
# centers for the nearby radius search, not destination coordinates.
CITY_CENTER_FALLBACKS = {
    "indore": (22.7196, 75.8577),
    "bhopal": (23.2599, 77.4126),
    "mumbai": (19.0760, 72.8777),
    "delhi": (28.6139, 77.2090),
    "jaipur": (26.9124, 75.7873),
    "agra": (27.1767, 78.0081),
    "pune": (18.5204, 73.8567),
    "hyderabad": (17.3850, 78.4867),
    "bengaluru": (12.9716, 77.5946),
    "bangalore": (12.9716, 77.5946),
    "chennai": (13.0827, 80.2707),
    "kolkata": (22.5726, 88.3639),
    "varanasi": (25.3176, 82.9739),
    "udaipur": (24.5854, 73.7125),
}


# Connect CSS and static files
app.mount("/static", StaticFiles(directory=str(BASE_DIR / "static")), name="static")

# Connect HTML templates
templates = Jinja2Templates(directory=str(BASE_DIR / "templates"))


class GoogleSignInPayload(BaseModel):
    credential: str


class EmailPasswordPayload(BaseModel):
    email: str
    password: str
    name: str | None = None


def _normalize_email(email: str) -> str:
    normalized = email.strip().lower()
    if len(normalized) > 320 or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", normalized):
        raise HTTPException(status_code=400, detail="Enter a valid email address.")
    return normalized


def _hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    derived = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=2**14, r=8, p=1, dklen=64)
    return f"scrypt$16384$8$1${salt.hex()}${derived.hex()}"


def _verify_password(password: str, stored_hash: str | None) -> bool:
    if not stored_hash:
        return False
    try:
        algorithm, n, r, p, salt_hex, digest_hex = stored_hash.split("$")
        if algorithm != "scrypt" or (int(n), int(r), int(p)) != (16384, 8, 1):
            return False
        expected = bytes.fromhex(digest_hex)
        actual = hashlib.scrypt(
            password.encode("utf-8"), salt=bytes.fromhex(salt_hex),
            n=16384, r=8, p=1, dklen=len(expected),
        )
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


def _finish_login(db: Session, request: Request, user: models.User, method: str) -> dict:
    user.last_login_at = datetime.now(timezone.utc)
    db.add(models.LoginEvent(user_id=user.id, method=method))
    db.commit()
    request.session.clear()
    request.session["user_id"] = user.id
    return {"ok": True, "name": user.name, "redirect": "/"}


@app.get("/login")
def login_page(request: Request):
    if request.session.get("user_id"):
        return RedirectResponse(url="/", status_code=303)
    return templates.TemplateResponse(
        request=request,
        name="login.html",
        context={"google_client_id": os.getenv("GOOGLE_CLIENT_ID", "").strip()},
    )


@app.post("/auth/register")
def register_with_email(payload: EmailPasswordPayload, request: Request, db: Session = Depends(get_db)):
    email = _normalize_email(payload.email)
    password = payload.password
    name = (payload.name or "").strip()
    if len(password) < 8 or len(password) > 128:
        raise HTTPException(status_code=400, detail="Choose a password between 8 and 128 characters.")
    if not name or len(name) > 100:
        raise HTTPException(status_code=400, detail="Enter your name (up to 100 characters).")
    if db.query(models.User.id).filter_by(email=email).first():
        raise HTTPException(status_code=409, detail="An account with this email already exists. Sign in instead.")

    user = models.User(
        google_sub=f"local:{uuid.uuid4().hex}",
        email=email,
        name=name,
        password_hash=_hash_password(password),
    )
    db.add(user)
    try:
        db.flush()
        db.add(models.LoginEvent(user_id=user.id, method="password"))
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(status_code=409, detail="An account with this email already exists. Sign in instead.") from exc
    db.refresh(user)
    request.session.clear()
    request.session["user_id"] = user.id
    return {"ok": True, "name": user.name, "redirect": "/"}


@app.post("/auth/login")
def sign_in_with_email(payload: EmailPasswordPayload, request: Request, db: Session = Depends(get_db)):
    email = _normalize_email(payload.email)
    if len(payload.password) > 128:
        raise HTTPException(status_code=401, detail="Email or password is incorrect.")
    user = db.query(models.User).filter_by(email=email).first()
    if not user or not _verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Email or password is incorrect.")
    return _finish_login(db, request, user, "password")


@app.post("/auth/google")
def google_sign_in(payload: GoogleSignInPayload, request: Request, db: Session = Depends(get_db)):
    """Verify the Google ID token server-side, then persist and sign in the user."""
    client_id = os.getenv("GOOGLE_CLIENT_ID", "").strip()
    if not client_id:
        raise HTTPException(status_code=503, detail="Google sign-in is not configured yet.")
    try:
        response = requests.get(
            "https://oauth2.googleapis.com/tokeninfo",
            params={"id_token": payload.credential},
            timeout=(3, 8),
        )
        if response.status_code != 200:
            raise HTTPException(status_code=401, detail="Google could not verify this sign-in.")
        identity = response.json()
    except requests.RequestException as exc:
        raise HTTPException(status_code=503, detail="Google sign-in is temporarily unavailable.") from exc

    if identity.get("aud") != client_id or identity.get("iss") not in {
        "accounts.google.com", "https://accounts.google.com"
    }:
        raise HTTPException(status_code=401, detail="Google sign-in token is invalid for this website.")
    if str(identity.get("email_verified", "")).lower() != "true" or not identity.get("sub") or not identity.get("email"):
        raise HTTPException(status_code=401, detail="Use a Google account with a verified email address.")

    user = db.query(models.User).filter_by(google_sub=identity["sub"]).first()
    if user is None:
        user = db.query(models.User).filter_by(email=identity["email"].lower()).first()
    if user is None:
        user = models.User(
            google_sub=identity["sub"],
            email=identity["email"].lower(),
            name=identity.get("name") or identity["email"].split("@")[0],
            picture_url=identity.get("picture"),
        )
        db.add(user)
    else:
        user.google_sub = identity["sub"]
        user.email = identity["email"].lower()
        user.name = identity.get("name") or user.name
        user.picture_url = identity.get("picture") or user.picture_url
        user.last_login_at = datetime.now(timezone.utc)
    db.flush()
    db.add(models.LoginEvent(user_id=user.id, method="google"))
    db.commit()
    db.refresh(user)
    request.session.clear()
    request.session["user_id"] = user.id
    return {"ok": True, "name": user.name, "redirect": "/"}


@app.post("/logout")
def logout(request: Request):
    request.session.clear()
    return RedirectResponse(url="/", status_code=303)


def _destination_values(payload: schemas.DestinationCreate) -> dict:
    """Translate API-friendly JSON fields into SQLite text columns."""
    values = payload.model_dump()
    for field in (
        "category_tags", "fee_details", "transport_options", "vibe_tags",
        "nearby_itinerary", "local_tips",
    ):
        values[field] = json.dumps(values[field], ensure_ascii=False)
    return values


def _index_destination(destination: models.Destination) -> None:
    vector, model_name = embed_text(text_for_destination(destination))
    destination.embedding = json.dumps(vector)
    destination.embedding_model = model_name


def _live_osm_city_places(city: str, lat: float, lon: float, radius_km: float, limit: int) -> list[dict]:
    """Fetch a small live OSM set when the local directory has no city records."""
    radius_m = int(min(max(radius_km, 1), 100) * 1000)
    query = f"""
    [out:json][timeout:20];
    (
      nwr(around:{radius_m},{lat},{lon})[\"tourism\"~\"attraction|museum|viewpoint|artwork|zoo|gallery\"];
      nwr(around:{radius_m},{lat},{lon})[\"historic\"];
      nwr(around:{radius_m},{lat},{lon})[\"leisure\"~\"park|garden|nature_reserve\"];
      nwr(around:{radius_m},{lat},{lon})[\"natural\"~\"beach|hot_spring|peak|waterfall\"];
      nwr(around:{radius_m},{lat},{lon})[\"amenity\"=\"place_of_worship\"];
    );
    out center tags {min(limit * 2, 100)};
    """
    for endpoint in (
        "https://overpass.kumi.systems/api/interpreter",
        "https://overpass-api.de/api/interpreter",
    ):
        try:
            response = requests.post(
                endpoint,
                data={"data": query},
                headers={"User-Agent": "ExploreIndiaTourism/1.0 (live destination search)"},
                timeout=(5, 25),
            )
            response.raise_for_status()
            elements = response.json().get("elements", [])
            found = []
            seen = set()
            for element in elements:
                tags = element.get("tags") or {}
                name = tags.get("name")
                point = element if "lat" in element else element.get("center") or {}
                if not name or point.get("lat") is None or point.get("lon") is None:
                    continue
                key = (name.casefold(), round(float(point["lat"]), 4), round(float(point["lon"]), 4))
                if key in seen:
                    continue
                seen.add(key)
                place_lat, place_lon = float(point["lat"]), float(point["lon"])
                distance = coordinate_distance_km(lat, lon, place_lat, place_lon)
                if distance > radius_km:
                    continue
                categories = sorted({tags[key] for key in (
                    "tourism", "historic", "leisure", "natural", "amenity"
                ) if tags.get(key)})
                found.append({
                    "id": f"osm-{element.get('type')}-{element.get('id')}",
                    "name": name,
                    "city": tags.get("addr:city") or city,
                    "district": tags.get("addr:district") or tags.get("addr:suburb"),
                    "state": tags.get("addr:state"),
                    "country": "India",
                    "latitude": place_lat,
                    "longitude": place_lon,
                    "address": ", ".join(filter(None, [tags.get("addr:street"), tags.get("addr:suburb"), tags.get("addr:city") or city])),
                    "description": tags.get("description") or tags.get("tourism") or "Tourist place listed in OpenStreetMap.",
                    "famous_for": None,
                    "category_tags": categories,
                    "distance_km": round(distance, 2),
                    "estimated_travel_minutes": round(distance * 2),
                    "entry_fee": 0,
                    "fee_details": {},
                    "opening_hours": tags.get("opening_hours"),
                    "closed_days": None,
                    "booking_url": tags.get("website"),
                    "information_url": None,
                    "best_months": None,
                    "ideal_time": None,
                    "average_duration_minutes": None,
                    "crowd_level": None,
                    "railway_station": None,
                    "airport": None,
                    "transport_options": [],
                    "wheelchair_accessible": tags.get("wheelchair"),
                    "parking_available": tags.get("parking"),
                    "vibe_tags": [],
                    "nearby_itinerary": [],
                    "local_tips": [],
                    "rating": 0,
                    "review_count": 0,
                    "score": 0,
                    "source": "OpenStreetMap · live",
                })
            found.sort(key=lambda item: item["distance_km"])
            return found[:limit]
        except (requests.RequestException, ValueError, TypeError):
            continue
    return []


# Website Home Page
@app.get("/")
def home(
    request: Request,
    city: str = "",
    state: str = "",
    page: int = Query(1, ge=1),
    db: Session = Depends(get_db)
):
    query = db.query(models.Destination)

    if city:
        term = f"%{city.strip()}%"
        query = query.filter(or_(
            models.Destination.city.ilike(term),
            models.Destination.district.ilike(term),
            models.Destination.state.ilike(term),
            models.Destination.name.ilike(term),
        ))
    if state:
        query = query.filter(models.Destination.state.ilike(f"%{state.strip()}%"))

    page_size = 24
    total_count = query.count()
    total_pages = max(1, math.ceil(total_count / page_size))
    page = min(page, total_pages)
    destinations = query.order_by(
        models.Destination.state, models.Destination.city, models.Destination.name
    ).offset((page - 1) * page_size).limit(page_size).all()

    return templates.TemplateResponse(
        request=request,
        name="index.html",
        context={
            "destinations": destinations,
            "city": city,
            "state": state,
            "states": INDIAN_REGIONS,
            "page": page,
            "page_size": page_size,
            "total_count": total_count,
            "total_pages": total_pages,
            "current_user": (
                db.query(models.User).filter_by(id=request.session.get("user_id")).first()
                if request.session.get("user_id") else None
            ),
        }
    )


# Add destination through website form
@app.post("/add-destination")
def add_destination_form(
    name: str = Form(...),
    city: str = Form(...),
    state: str = Form(...),
    country: str = Form("India"),
    famous_for: str = Form(""),
    description: str = Form(""),
    entry_fee: float = Form(0),
    district: str = Form(""),
    latitude: float | None = Form(None),
    longitude: float | None = Form(None),
    category_tags: str = Form(""),
    db: Session = Depends(get_db)
):
    if (latitude is None) != (longitude is None):
        raise HTTPException(status_code=400, detail="Provide both latitude and longitude, or leave both blank.")

    new_destination = models.Destination(
        name=name,
        city=city,
        state=state,
        country=country,
        famous_for=famous_for,
        description=description,
        entry_fee=entry_fee,
        district=district or None,
        latitude=latitude,
        longitude=longitude,
        category_tags=json.dumps([tag.strip() for tag in category_tags.split(",") if tag.strip()]),
    )

    _index_destination(new_destination)

    db.add(new_destination)
    db.commit()

    return RedirectResponse(url="/", status_code=303)


@app.get("/api/search")
def geo_semantic_search(
    q: str = Query(..., min_length=2, max_length=300),
    lat: float | None = Query(None, ge=-90, le=90),
    lon: float | None = Query(None, ge=-180, le=180),
    city: str | None = Query(None, max_length=120),
    state: str | None = Query(None, max_length=120),
    radius_km: float = Query(25, ge=5, le=100),
    limit: int = Query(20, ge=1, le=50),
    include_google: bool = True,
    db: Session = Depends(get_db),
):
    """Search a geospatial candidate set, then rank it by semantic relevance."""
    if (lat is None) != (lon is None):
        raise HTTPException(status_code=400, detail="Provide both lat and lon, or neither.")

    search_lat, search_lon = lat, lon
    location_mode = "nearby" if lat is not None else "nationwide"
    if search_lat is None and city:
        try:
            search_lat, search_lon = get_city_coordinates(city)
            location_mode = "city_radius"
        except HTTPException:
            fallback = CITY_CENTER_FALLBACKS.get(city.strip().casefold())
            if fallback:
                search_lat, search_lon = fallback
                location_mode = "city_radius"
            else:
                location_mode = "city"

    query = db.query(models.Destination)
    if search_lat is not None and search_lon is not None:
        lat = search_lat
        lon = search_lon
        lat_delta = radius_km / 110.574
        cos_lat = max(0.05, abs(math.cos(math.radians(lat))))
        lon_delta = min(180, radius_km / (111.320 * cos_lat))
        try:
            candidate_ids = db.execute(
                sql_text("""
                    SELECT id FROM destination_geo
                    WHERE min_lat <= :max_lat AND max_lat >= :min_lat
                      AND min_lon <= :max_lon AND max_lon >= :min_lon
                """),
                {
                    "min_lat": max(-90, lat - lat_delta),
                    "max_lat": min(90, lat + lat_delta),
                    "min_lon": max(-180, lon - lon_delta),
                    "max_lon": min(180, lon + lon_delta),
                },
            ).scalars().all()
            query = query.filter(models.Destination.id.in_(candidate_ids))
        except Exception:
            # R*Tree is optional on custom SQLite builds; exact Haversine checks
            # below still enforce the radius when falling back to a table scan.
            pass
    elif city:
        location_mode = "city"
        query = query.filter(func.lower(models.Destination.city).contains(city.lower()))

    if state:
        query = query.filter(func.lower(models.Destination.state).contains(state.lower()))

    candidates = query.limit(5000).all()
    query_vector, query_model = embed_text(q)
    ranked = []
    for place in candidates:
        distance = None
        if search_lat is not None and search_lon is not None:
            if place.latitude is None or place.longitude is None:
                continue
            distance = coordinate_distance_km(search_lat, search_lon, place.latitude, place.longitude)
            if distance > radius_km:
                continue

        relevance = semantic_score(q, query_vector, query_model, place)
        proximity = max(0.0, 1.0 - (distance / radius_km)) if distance is not None else 0.0
        rating = min(5.0, max(0.0, place.rating or 0.0)) / 5.0
        score = 0.72 * relevance + 0.20 * proximity + 0.08 * rating
        ranked.append((score, place, distance))

    ranked.sort(key=lambda item: (item[0], item[1].rating or 0), reverse=True)
    selected = ranked[:limit]
    results = [serialize_destination(place, distance, score) for score, place, distance in selected]

    # A fresh installation may have no ingested destinations for the requested
    # city. Fall back to live OSM so city searches still return usable places.
    if not results and city and search_lat is not None and search_lon is not None:
        results = _live_osm_city_places(city, search_lat, search_lon, radius_km, limit)

    # Derive a small nearby itinerary from indexed destinations within 3 km.
    # It includes attractions and food places only when they exist in the data.
    if selected:
        geo_places = db.query(models.Destination).filter(
            models.Destination.latitude.isnot(None),
            models.Destination.longitude.isnot(None),
        ).limit(10000).all()
        for result in results:
            if result["latitude"] is None or result["longitude"] is None:
                continue
            nearby = []
            for other in geo_places:
                if other.id == result["id"]:
                    continue
                separation = coordinate_distance_km(
                    result["latitude"], result["longitude"], other.latitude, other.longitude
                )
                tags = " ".join(parse_json(other.category_tags, []) or []).lower()
                if separation <= 3 and (
                    separation <= 1.5 or any(word in tags for word in ("restaurant", "cafe", "food", "attraction"))
                ):
                    nearby.append({
                        "name": other.name,
                        "city": other.city,
                        "category_tags": parse_json(other.category_tags, []),
                        "distance_km": round(separation, 2),
                    })
            result["nearby_itinerary"] = sorted(nearby, key=lambda item: item["distance_km"])[:3]

    google_results = []
    if include_google and search_lat is not None and search_lon is not None:
        google_results = search_google_places(q, search_lat, search_lon, radius_km)

    return {
        "query": q,
        "location_mode": location_mode,
        "radius_km": radius_km if location_mode in {"nearby", "city_radius"} else None,
        "total": len(results) + len(google_results),
        "results": results,
        "google_results": google_results,
        "sources": (["local directory"] if selected else [])
        + (["OpenStreetMap (live)"] if results and not selected else [])
        + (["Google Places (live)"] if google_results else []),
    }


@app.get("/api/discovery/live")
def discovery_live_search(
    q: str = Query(..., min_length=2, max_length=200),
    city: str = Query("", max_length=120),
    lat: float | None = Query(None, ge=-90, le=90),
    lon: float | None = Query(None, ge=-180, le=180),
    radius_km: int = Query(25, ge=1, le=100),
):
    """Optional, non-persistent Google Places API (New) search supplement."""
    if (lat is None) != (lon is None):
        raise HTTPException(status_code=400, detail="Provide both lat and lon, or neither.")
    return {"results": search_google_text(q, city, lat, lon, radius_km), "source": "Google Places (live)"}


@app.get("/api/discovery/mappls")
def discovery_mappls_search(
    q: str = Query(..., min_length=2, max_length=200),
    city: str = Query("", max_length=120),
    lat: float | None = Query(None, ge=-90, le=90),
    lon: float | None = Query(None, ge=-180, le=180),
):
    """Optional live Mappls place search; provider records are not persisted."""
    if (lat is None) != (lon is None):
        raise HTTPException(status_code=400, detail="Provide both lat and lon, or neither.")
    return {"results": search_mappls_text(q, city, lat, lon), "source": "Mappls (live)"}


@app.get("/api/discovery/place/{place_id}")
def discovery_google_details(place_id: str):
    details = get_google_place_details(place_id)
    if details is None:
        raise HTTPException(status_code=404, detail="Google Place details are unavailable.")
    return details


@app.get("/api/discovery/nearby")
def discovery_google_nearby(
    lat: float = Query(..., ge=-90, le=90),
    lon: float = Query(..., ge=-180, le=180),
    radius_km: int = Query(25, ge=1, le=100),
):
    """Google Places API (New) Nearby Search for GPS discovery."""
    return {"results": search_google_nearby(lat, lon, radius_km), "source": "Google Places (Nearby Search)"}


@app.get("/api/discovery/photo")
def discovery_google_photo(name: str = Query(..., min_length=10, max_length=500)):
    """Proxy a Places photo resource without exposing the server API key."""
    import os

    api_key = os.getenv("GOOGLE_PLACES_API_KEY")
    if not api_key:
        raise HTTPException(status_code=404, detail="Google Places is not configured.")
    if not name.startswith("places/") or "/photos/" not in name or ".." in name:
        raise HTTPException(status_code=400, detail="Invalid photo resource.")
    try:
        image_response = requests.get(
            f"https://places.googleapis.com/v1/{name}/media",
            params={"maxWidthPx": 1200, "key": api_key}, timeout=(4, 15),
        )
        image_response.raise_for_status()
        content_type = image_response.headers.get("content-type", "image/jpeg")
        if not content_type.startswith("image/"):
            raise HTTPException(status_code=502, detail="Google did not return a photo.")
        return Response(content=image_response.content, media_type=content_type, headers={"Cache-Control": "public, max-age=3600"})
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail="Could not load the Google Place photo.") from exc


@app.get("/api/discovery/free-photo")
def discovery_free_photo(
    name: str = Query(..., min_length=2, max_length=160),
    city: str = Query("", max_length=100),
    state: str = Query("", max_length=100),
):
    """Return a free-to-reuse Commons photo with its required attribution."""
    photo = find_commons_photo(name, city, state)
    return {"photo": photo}


@app.get("/api/discovery/free-photos")
def discovery_free_photos(
    name: str = Query(..., min_length=2, max_length=160),
    city: str = Query("", max_length=100),
    state: str = Query("", max_length=100),
):
    """Return multiple Wikimedia Commons photos with license attribution."""
    return {"photos": find_commons_photos(name, city, state, limit=5)}


_travel_assistant_requests: dict[str, list[float]] = {}


@app.post("/api/ai/travel-assistant")
def ai_travel_assistant(request: Request, payload: dict = Body(...)):
    """Short, non-persistent travel planning chat through the server-side Gemini key."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        raise HTTPException(status_code=503, detail="The travel assistant is not configured yet.")

    messages = payload.get("messages")
    if not isinstance(messages, list) or not 1 <= len(messages) <= 12:
        raise HTTPException(status_code=422, detail="Send between 1 and 12 chat messages.")

    contents = []
    for message in messages:
        if not isinstance(message, dict) or message.get("role") not in {"user", "model"}:
            raise HTTPException(status_code=422, detail="Chat messages must have a user or model role.")
        text_value = message.get("text")
        if not isinstance(text_value, str) or not text_value.strip() or len(text_value) > 1600:
            raise HTTPException(status_code=422, detail="Each message must contain 1 to 1600 characters.")
        contents.append({"role": message["role"], "parts": [{"text": text_value.strip()}]})
    if contents[-1]["role"] != "user":
        raise HTTPException(status_code=422, detail="The last chat message must be from the user.")

    now = time.monotonic()
    client_ip = request.client.host if request.client else "unknown"
    recent = [stamp for stamp in _travel_assistant_requests.get(client_ip, []) if now - stamp < 60]
    if len(recent) >= 10:
        raise HTTPException(status_code=429, detail="Please wait a minute before asking the assistant again.")
    recent.append(now)
    _travel_assistant_requests[client_ip] = recent

    system_prompt = (
        "You are Explore India’s friendly travel-planning assistant. Help visitors plan practical trips in India. "
        "Use this curated directory when relevant: Madhya Pradesh—Khajuraho, Sanchi, Bandhavgarh, Ujjain, "
        "Pachmarhi, Orchha, Mandu, Gwalior. Rajasthan—Amer Fort, Hawa Mahal, Udaipur City Palace, "
        "Jaisalmer Fort, Mehrangarh, Ranthambore, Pushkar, Mount Abu. Ask one concise follow-up if key trip details "
        "are missing. Keep answers clear and useful, and format suggested itineraries as short day-by-day plans. "
        "Do not invent live transport schedules, ticket prices, opening hours, permits, or current safety conditions. "
        "Tell the visitor to verify changing details with the official operator or tourism authority. Stay focused on travel."
    )
    try:
        response = requests.post(
            "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.8-flash:generateContent",
            headers={"x-goog-api-key": api_key, "Content-Type": "application/json"},
            json={
                "system_instruction": {"parts": [{"text": system_prompt}]},
                "contents": contents,
                "generationConfig": {"temperature": 0.65, "maxOutputTokens": 700},
            },
            timeout=(5, 35),
        )
        response.raise_for_status()
        data = response.json()
        answer = "".join(part.get("text", "") for part in data.get("candidates", [{}])[0].get("content", {}).get("parts", []))
        if not answer.strip():
            raise HTTPException(status_code=502, detail="Gemini did not return a travel answer. Try rephrasing your question.")
        return {"answer": answer.strip(), "model": "gemini-3.8-flash"}
    except requests.Timeout as exc:
        raise HTTPException(status_code=504, detail="The travel assistant took too long to respond. Try again.") from exc
    except requests.HTTPError as exc:
        provider_status = exc.response.status_code if exc.response is not None else 0
        if provider_status in {401, 403}:
            raise HTTPException(status_code=503, detail="Gemini did not accept this key. Check that it is active and enabled for the Gemini API.") from exc
        if provider_status == 429:
            raise HTTPException(status_code=429, detail="Gemini is temporarily rate-limiting requests. Please try again shortly.") from exc
        raise HTTPException(status_code=502, detail="Gemini is temporarily unavailable. Please try again shortly.") from exc
    except requests.RequestException as exc:
        raise HTTPException(status_code=502, detail="Could not reach the Gemini travel assistant.") from exc


# API Home
@app.get("/api")
def api_home():
    return {
        "message": "Welcome to Travel and Tourism API"
    }


# Get all destinations
@app.get(
    "/destinations",
    response_model=list[schemas.DestinationResponse]
)
def get_destinations(db: Session = Depends(get_db)):
    return [serialize_destination(item, None, 0) for item in db.query(models.Destination).all()]


# Get destination by ID
@app.get(
    "/destinations/{destination_id}",
    response_model=schemas.DestinationResponse
)
def get_destination(
    destination_id: int,
    db: Session = Depends(get_db)
):
    destination = db.query(models.Destination).filter(
        models.Destination.id == destination_id
    ).first()

    if destination is None:
        raise HTTPException(
            status_code=404,
            detail="Destination not found"
        )

    return serialize_destination(destination, None, 0)


# Search destination API
@app.get(
    "/search",
    response_model=list[schemas.DestinationResponse]
)
def search_destination(
    city: str,
    db: Session = Depends(get_db)
):
    return db.query(models.Destination).filter(
        models.Destination.city.ilike(city)
    ).all()


# Add destination API
@app.post(
    "/destinations",
    response_model=schemas.DestinationResponse
)
def add_destination(
    destination: schemas.DestinationCreate,
    db: Session = Depends(get_db)
):
    new_destination = models.Destination(**_destination_values(destination))
    _index_destination(new_destination)

    db.add(new_destination)
    db.commit()
    db.refresh(new_destination)

    return serialize_destination(new_destination, None, 0)


# Update destination API
@app.put(
    "/destinations/{destination_id}",
    response_model=schemas.DestinationResponse
)
def update_destination(
    destination_id: int,
    updated_data: schemas.DestinationCreate,
    db: Session = Depends(get_db)
):
    destination = db.query(models.Destination).filter(
        models.Destination.id == destination_id
    ).first()

    if destination is None:
        raise HTTPException(
            status_code=404,
            detail="Destination not found"
        )

    for key, value in _destination_values(updated_data).items():
        setattr(destination, key, value)

    _index_destination(destination)

    db.commit()
    db.refresh(destination)

    return serialize_destination(destination, None, 0)


# Delete destination API
@app.delete("/destinations/{destination_id}")
def delete_destination(
    destination_id: int,
    db: Session = Depends(get_db)
):
    destination = db.query(models.Destination).filter(
        models.Destination.id == destination_id
    ).first()

    if destination is None:
        raise HTTPException(
            status_code=404,
            detail="Destination not found"
        )

    db.delete(destination)
    db.commit()

    return {
        "message": "Destination deleted successfully"
    }


# Get city coordinates using OpenStreetMap Nominatim
def get_city_coordinates(city):

    url = "https://nominatim.openstreetmap.org/search"

    params = {
        "q": f"{city}, India",
        "format": "jsonv2",
        "limit": 1
    }

    headers = {
        "User-Agent": "TravelTourismStudentProject/1.0"
    }

    try:
        response = requests.get(
            url,
            params=params,
            headers=headers,
            timeout=15
        )

        print("Nominatim Status:", response.status_code)

        response.raise_for_status()

        data = response.json()

        if not data:
            raise HTTPException(
                status_code=404,
                detail=f"City not found: {city}"
            )

        latitude = float(data[0]["lat"])
        longitude = float(data[0]["lon"])

        return latitude, longitude

    except requests.RequestException as e:
        print("Nominatim Error:", repr(e))

        raise HTTPException(
            status_code=502,
            detail="Unable to find city coordinates. Please try again."
        )


# Get tourist places using OpenStreetMap Overpass API
@app.get("/api/places")
def get_tourist_places(
    city: str,
    category: str = "tourism.attraction",
    db: Session = Depends(get_db)
):

    allowed_categories = [
        "tourism.attraction",
        "tourism.sights",
        "accommodation.hotel"
    ]

    if category not in allowed_categories:
        raise HTTPException(
            status_code=400,
            detail="Invalid category"
        )

    city_name = city.strip()

    if not city_name:
        raise HTTPException(
            status_code=400,
            detail="Please enter a city name"
        )

    # STEP 1: Check SQLite cache first
    cached_places = db.query(models.TouristPlace).filter(
        models.TouristPlace.city.ilike(city_name),
        models.TouristPlace.category == category
    ).all()

    if cached_places:

        places = []

        for item in cached_places:

            places.append({
                "name": item.name,
                "address": item.address,
                "latitude": item.latitude,
                "longitude": item.longitude,
                "categories": json.loads(item.categories or "[]")
            })

        print(
            f"Returning {len(places)} places for "
            f"{city_name} from SQLite cache"
        )

        return {
            "city": city_name,
            "total_places": len(places),
            "places": places,
            "source": "SQLite Cache"
        }

    # STEP 2: If cache is empty, fetch from external API
    print(
        f"Cache miss for {city_name}. "
        "Fetching from OpenStreetMap."
    )

    lat, lon = get_city_coordinates(city_name)

    # Search within 5 km
    radius = 5000

    if category == "tourism.attraction":

        category_query = f"""
        nwr(around:{radius},{lat},{lon})["tourism"="attraction"];
        nwr(around:{radius},{lat},{lon})["historic"];
        """

    elif category == "tourism.sights":

        category_query = f"""
        nwr(around:{radius},{lat},{lon})["tourism"="viewpoint"];
        nwr(around:{radius},{lat},{lon})["tourism"="museum"];
        nwr(around:{radius},{lat},{lon})["tourism"="gallery"];
        """

    else:

        category_query = f"""
        nwr(around:{radius},{lat},{lon})["tourism"="hotel"];
        nwr(around:{radius},{lat},{lon})["tourism"="guest_house"];
        nwr(around:{radius},{lat},{lon})["tourism"="hostel"];
        nwr(around:{radius},{lat},{lon})["tourism"="motel"];
        """

    overpass_query = f"""
    [out:json][timeout:20];
    (
        {category_query}
    );
    out center tags;
    """

    # Primary and backup Overpass servers
    overpass_servers = [
        "https://overpass.kumi.systems/api/interpreter",
        "https://overpass-api.de/api/interpreter"
    ]

    headers = {
        "User-Agent": "TravelTourismStudentProject/1.0"
    }

    data = None

    for server in overpass_servers:

        try:
            print("Trying Overpass Server:", server)

            response = requests.post(
                server,
                data={"data": overpass_query},
                headers=headers,
                timeout=(5, 25)
            )

            print("Overpass Status:", response.status_code)

            response.raise_for_status()

            data = response.json()

            print("Overpass data received successfully")

            break

        except (requests.RequestException, ValueError) as e:

            print("Overpass Server Failed:", repr(e))

    if data is None:
        raise HTTPException(
            status_code=502,
            detail="Tourist places service is unavailable. Please try again later."
        )

    # STEP 3: Extract places and save in SQLite
    places = []

    for item in data.get("elements", []):

        tags = item.get("tags", {})

        name = tags.get("name")

        if not name:
            continue

        if "lat" in item:
            latitude = item.get("lat")
            longitude = item.get("lon")

        else:
            center = item.get("center", {})

            latitude = center.get("lat")
            longitude = center.get("lon")

        if latitude is None or longitude is None:
            continue

        address_parts = [
            tags.get("addr:street"),
            tags.get("addr:city"),
            tags.get("addr:state")
        ]

        address = ", ".join(
            part for part in address_parts if part
        )

        if not address:
            address = f"{city_name}, India"

        categories = [
            tags.get("tourism", ""),
            tags.get("historic", "")
        ]

        place = {
            "name": name,
            "address": address,
            "latitude": latitude,
            "longitude": longitude,
            "categories": categories
        }

        places.append(place)

        # Save place in SQLite
        db.add(models.TouristPlace(
            city=city_name,
            category=category,
            name=name,
            address=address,
            latitude=latitude,
            longitude=longitude,
            categories=json.dumps(categories)
        ))

    # STEP 4: Save all fetched places
    if places:

        try:
            db.commit()

            print(
                f"Saved {len(places)} places in SQLite cache"
            )

        except Exception as e:

            db.rollback()

            print("Database cache save failed:", repr(e))

            raise HTTPException(
                status_code=500,
                detail="Places were fetched but could not be saved in the database."
            )

    return {
        "city": city_name,
        "total_places": len(places),
        "places": places,
        "source": "OpenStreetMap API"
    }


# Get weather information using Open-Meteo
@app.get("/api/weather")
def get_weather(
    city: str | None = None,
    lat: float | None = Query(None, ge=-90, le=90),
    lon: float | None = Query(None, ge=-180, le=180),
):

    if (lat is None) != (lon is None):
        raise HTTPException(status_code=400, detail="Provide both lat and lon, or neither.")
    if lat is None:
        if not city:
            raise HTTPException(status_code=400, detail="Provide a city or coordinates.")
        lat, lon = get_city_coordinates(city)

    url = "https://api.open-meteo.com/v1/forecast"

    params = {
        "latitude": lat,
        "longitude": lon,
        "current": (
            "temperature_2m,"
            "relative_humidity_2m,"
            "apparent_temperature,"
            "precipitation,"
            "wind_speed_10m"
        )
    }

    try:
        response = requests.get(
            url,
            params=params,
            timeout=15
        )

        response.raise_for_status()

        data = response.json()

        air_quality = None
        try:
            air_response = requests.get(
                "https://air-quality-api.open-meteo.com/v1/air-quality",
                params={
                    "latitude": lat,
                    "longitude": lon,
                    "current": "us_aqi,pm2_5",
                },
                timeout=8,
            )
            air_response.raise_for_status()
            air_quality = air_response.json().get("current")
        except (requests.RequestException, ValueError):
            pass

        return {
            "city": city,
            "latitude": lat,
            "longitude": lon,
            "weather": data["current"],
            "air_quality": air_quality,
        }

    except requests.RequestException as e:

        print("Weather Error:", repr(e))

        raise HTTPException(
            status_code=502,
            detail="Unable to fetch weather information"
        )
