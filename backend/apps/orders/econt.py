import base64
import json
import logging
from urllib import error as urllib_error
from urllib import request as urllib_request

from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger(__name__)

OFFICES_CACHE_KEY = "econt_offices_v1_BGR"
OFFICES_CACHE_TTL = 60 * 60 * 6 # 6 hours

class EcontUnavailableError(Exception):
    """Raised when Econt's API cannot be reached or returns an invalid response."""

def _basic_auth_header(username: str, password: str) -> str:
    raw = f"{username}:{password}".encode("utf-8")
    return "Basic " + base64.b64encode(raw).decode("ascii")

def fetch_econt_offices(country_code: str = "BGR") -> list[dict]:
    """Fetch and cache the normalized list of Econt offices for Bulgaria."""
    cache_key = f"econt_offices_v1_{country_code}"
    cached = cache.get(cache_key)
    if cached is not None:
        return cached

    base_url = getattr(settings, "ECONT_API_URL", "https://demo.econt.com/ee/services").rstrip("/")
    username = getattr(settings, "ECONT_API_USER", "")
    password = getattr(settings, "ECONT_API_PASSWORD", "")

    url = f"{base_url}/Nomenclatures/NomenclaturesService.getOffices.json"
    payload = json.dumps({"countryCode": country_code}).encode("utf-8")

    headers = {"COntent-Type": "application/json", "Accept": "application/json"}
    if username or password:
        headers["Authorization"] = _basic_auth_header(username, password)

    req = urllib_request.Request(url, data=payload, headers=headers, method="POST")

    try:
        with urllib_request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except (urllib_error.URLError, TimeoutError, ValueError, OSError) as exc:
        logger.warning("Failed to fetch Econt offices from %s: %s", url, exc)
        raise EcontUnavailableError("Econt office directory is temporarily unavailable.") from exc

    raw_offices = data.get("offices") or []
    normalized = []

    for item in raw_offices:
        code = str(item.get("code") or "").strip()
        name = (item.get("name") or "").strip()
        if not code or not name:
            continue

        addr = item.get("address") or {}
        city_obj = addr.get("city") or {}
        city_bg = (city_obj.get("name") or "").strip()
        city_en = (city_obj.get("nameEn") or city_bg).strip()
        name_en = (item.get("nameEn") or name).strip()
        full_addr_bg = (addr.get("fullAddress") or "").strip()
        full_addr_en = (addr.get("fullAddressEn") or full_addr_bg).strip()

        normalized.append(
            {
                "code": code,
                "name": name,
                "name_en": name_en,
                "city": city_bg,
                "city_en": city_en,
                "address": full_addr_en,
                "address_bg": full_addr_bg,
                "is_aps": bool(item.get("isAPS", False)),
            }
        )

    normalized.sort(key=lambda o: (o["city_en"].lower(), o["name_en"].lower()))
    if normalized:
        cache.set(cache_key, normalized, timeout=OFFICES_CACHE_TTL)
    return normalized

def search_econt_offices(query: str = "", city: str = "", limit: int = 25) -> dict:
    """Filter cached Econt offices by city and/or bilingual search terms."""
    offices = fetch_econt_offices("BGR")

    # Build sorted unique city list (English + Bulgarian display)
    cities_map: dict[str, dict] = {}
    for o in offices:
        key = o["city_en"].lower() or o["city"].lower()
        if key and key not in cities_map:
            cities_map[key] = {"name": o["city_en"] or o["city"], "name_bg": o["city"]}
    cities = sorted(cities_map.values(), key=lambda c: c["name"].lower())

    filtered = offices
    city_clean = city.strip().lower()
    if city_clean:
        filtered = [
            o
            for o in filtered
            if o["city_en"].lower() == city_clean or o["city"].lower() == city_clean
        ]

    terms = [t.lower() for t in query.strip().split()[:6] if t]
    if terms:
        def matches(o: dict) -> bool:
            haystack = " ".join(
                (
                    o["code"],
                    o["name"],
                    o["name_en"],
                    o["city"],
                    o["city_en"],
                    o["address"],
                    o["address_bg"],
                )
            ).lower()
            return all(term in haystack for term in terms)

        filtered = [o for o in filtered if matches(o)]

    safe_limit = max(1, min(limit, 50))
    return {
        "cities": cities,
        "offices": filtered[:safe_limit],
        "total": len(filtered),
    }

