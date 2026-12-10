"""No-key destination photos from freely licensed Wikimedia Commons files."""

from __future__ import annotations

import html
import re
import time
import requests


_cache: dict[str, tuple[float, dict | None]] = {}
_gallery_cache: dict[str, tuple[float, list[dict]]] = {}
_CACHE_SECONDS = 24 * 60 * 60


def _plain(value: str | None) -> str:
    value = re.sub(r"<[^>]*>", " ", value or "")
    return " ".join(html.unescape(value).split())


def find_commons_photo(name: str, city: str = "", state: str = "") -> dict | None:
    """Find one Commons image and return its thumbnail and attribution metadata."""
    query = " ".join(part.strip() for part in (name, city, state, "India") if part and part.strip())
    if len(query) < 3:
        return None
    cache_key = query.casefold()
    cached = _cache.get(cache_key)
    if cached and cached[0] > time.time():
        return cached[1]

    result = None
    try:
        response = requests.get(
            "https://commons.wikimedia.org/w/api.php",
            params={
                "action": "query",
                "generator": "search",
                "gsrsearch": query,
                "gsrnamespace": 6,
                "gsrlimit": 8,
                "prop": "imageinfo",
                "iiprop": "url|extmetadata",
                "iiurlwidth": 1200,
                "format": "json",
            },
            headers={"User-Agent": "ExploreIndiaTravelDiscovery/1.0 (Wikimedia Commons photo lookup)"},
            timeout=(4, 12),
        )
        response.raise_for_status()
        pages = (response.json().get("query") or {}).get("pages") or {}
        candidates = sorted(pages.values(), key=lambda page: page.get("index", 999))
        for page in candidates:
            info = ((page.get("imageinfo") or [{}])[0])
            metadata = info.get("extmetadata") or {}
            thumb = info.get("thumburl") or info.get("url")
            description_url = info.get("descriptionurl")
            license_name = _plain((metadata.get("LicenseShortName") or {}).get("value"))
            if not thumb or not description_url or not license_name:
                continue
            result = {
                "url": thumb,
                "title": page.get("title", "Wikimedia Commons image").removeprefix("File:"),
                "author": _plain((metadata.get("Artist") or {}).get("value")) or "Wikimedia Commons contributor",
                "license": license_name,
                "license_url": (metadata.get("LicenseUrl") or {}).get("value"),
                "source_url": description_url,
            }
            break
    except (requests.RequestException, ValueError, TypeError):
        result = None

    _cache[cache_key] = (time.time() + _CACHE_SECONDS, result)
    return result


def find_commons_photos(name: str, city: str = "", state: str = "", limit: int = 5) -> list[dict]:
    """Find several freely licensed Commons photos, each with attribution data."""
    query = " ".join(part.strip() for part in (name, city, state, "India") if part and part.strip())
    if len(query) < 3:
        return []
    cache_key = f"{query.casefold()}|{max(1, min(limit, 8))}"
    cached = _gallery_cache.get(cache_key)
    if cached and cached[0] > time.time():
        return cached[1]

    results: list[dict] = []
    try:
        response = requests.get(
            "https://commons.wikimedia.org/w/api.php",
            params={
                "action": "query", "generator": "search", "gsrsearch": query,
                "gsrnamespace": 6, "gsrlimit": max(8, min(limit * 3, 20)),
                "prop": "imageinfo", "iiprop": "url|extmetadata", "iiurlwidth": 1200,
                "format": "json",
            },
            headers={"User-Agent": "ExploreIndiaTravelDiscovery/1.0 (Wikimedia Commons photo lookup)"},
            timeout=(4, 12),
        )
        response.raise_for_status()
        pages = (response.json().get("query") or {}).get("pages") or {}
        for page in sorted(pages.values(), key=lambda item: item.get("index", 999)):
            info = (page.get("imageinfo") or [{}])[0]
            metadata = info.get("extmetadata") or {}
            thumb = info.get("thumburl") or info.get("url")
            description_url = info.get("descriptionurl")
            license_name = _plain((metadata.get("LicenseShortName") or {}).get("value"))
            if not thumb or not description_url or not license_name:
                continue
            results.append({
                "url": thumb,
                "title": page.get("title", "Wikimedia Commons image").removeprefix("File:"),
                "author": _plain((metadata.get("Artist") or {}).get("value")) or "Wikimedia Commons contributor",
                "license": license_name,
                "license_url": (metadata.get("LicenseUrl") or {}).get("value"),
                "source_url": description_url,
            })
            if len(results) >= max(1, min(limit, 8)):
                break
    except (requests.RequestException, ValueError, TypeError):
        results = []

    _gallery_cache[cache_key] = (time.time() + _CACHE_SECONDS, results)
    return results

