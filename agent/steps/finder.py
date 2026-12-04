import os
import re
import requests
from urllib.parse import urlparse
from dotenv import load_dotenv
from agent.utils import save_json, load_json

load_dotenv()
SERPER_KEY = os.getenv("SERPER_API_KEY")
MAX_BUSINESSES = 150

SHARED_DOMAINS = {"facebook.com", "instagram.com", "wa.me", "wa.link", "linktr.ee",
                  "justdial.com", "sites.google.com", "business.site",
                  "youtube.com", "google.com"}

SUFFIXES = ["pvtltd", "privatelimited", "ltd", "limited", "llp"]

def search_maps(query):
    response = requests.post(
        "https://google.serper.dev/maps",
        headers={"X-API-KEY": SERPER_KEY, "Content-Type": "application/json"},
        json={"q": query, "gl": "in"},
        timeout=30,
    )
    response.raise_for_status()
    return response.json().get("places", [])

def get_domain(url):
    if not url:
        return None

    if "://" not in url:
        url = "http://" + url

    url = urlparse(url).netloc.lower().removeprefix("www.")

    return url

def normalise_name(name):
    if not name:
        return None
    name = name.lower()
    name = re.sub(r"[^a-z0-9]", "", name)       
    for suffix in SUFFIXES:
        name = name.removesuffix(suffix)
    return name

def normalise_phone(phone):
    if not phone:
        return None
    digits = re.sub(r"\D", "", phone)   # keep only digits
    return digits[-10:] or None         

def group_into_businesses(places):
    groups = {}

    for place in places:
        if not place.get("title"):
            continue
        if not place.get("phoneNumber") and not place.get("website"):
            continue

        domain = get_domain(place.get("website"))
        if domain in SHARED_DOMAINS:
            domain = None

        key = (domain
               or normalise_phone(place.get("phoneNumber"))
               or f'{normalise_name(place.get("title"))}|{place.get("city")}')

        groups.setdefault(key, []).append(place)
    businesses = []

    for key, group in groups.items():
        main = max(group, key=lambda p: p.get("ratingCount") or 0)
        addresses = {p.get("address") for p in group if p.get("address")}
        total_reviews = sum(p.get("ratingCount") or 0 for p in group)
        cities = sorted({p.get("city") for p in group if p.get("city")})

        businesses.append({
            "name": main.get("title"),
            "website": main.get("website"),
            "phone": main.get("phoneNumber"),
            "address": main.get("address"),
            "rating": main.get("rating"),
            "review_count": total_reviews,
            "branch_count": max(len(addresses), 1),
            "cities": cities,
            "category": main.get("type"),
            "sub_type": main.get("sub_type"),
            "maps_cid": main.get("cid"),
            "is_authorised": "authori" in (main.get("title") or "").lower(),
            "is_doorstep": any(w in (main.get("title") or "").lower()
                   for w in ["doorstep", "home service", "on call"]),
            "maps_url": f"https://www.google.com/maps?cid={main.get('cid')}" if main.get("cid") else None,
        })

    return businesses


def finder(state):
    if not SERPER_KEY:
        raise RuntimeError("Set SERPER_API_KEY in .env")

    cached = load_json("raw_places")

    if cached:
        print(f"Using cached search results ({len(cached)} places)")
        places = cached
    else:
        places = []
        cities = [c.strip() for c in state["city"].split(",")]

        for city in cities:
            for sub in state["config"]["sub_types"]:
                for q in sub["search_queries"]:
                    query = f"{q} in {city}"
                    print(f"Searching: {query}")
                    try:
                        results = search_maps(query)
                    except Exception as e:
                        print(f"  failed: {e}")
                        continue
                    for r in results:
                        r["sub_type"] = sub["name"]
                        r["city"] = city
                    places.extend(results)

        save_json("raw_places", places)

    places = [p for p in places if "india" in (p.get("address") or "").lower()]
    businesses = group_into_businesses(places)
    businesses.sort(key=lambda b: (b["branch_count"], b["review_count"]), reverse=True)
    businesses = businesses[:MAX_BUSINESSES]

    print(f"{len(places)} listings → {len(businesses)} unique businesses kept")
    save_json("raw_businesses", businesses)
    state["raw_businesses"] = businesses
    return state