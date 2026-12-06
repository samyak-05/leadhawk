import re
from urllib.parse import urlparse

from agent.utils import save_json
from agent.steps.finder import get_domain, normalise_name, SHARED_DOMAINS

CITY_WORDS = {
    "delhi ncr": ["delhi", "noida", "gurgaon", "gurugram", "ghaziabad", "faridabad", "ncr"],
    "hyderabad": ["hyderabad", "secunderabad", "telangana"],
}

def clean(text):
    if not text:
        return ""
    text = re.sub(r"\s+", " ", text).strip().lower()
    return text

def verify_website_person(person, lead):
    name = clean(person.get("name"))
    quote = clean(person.get("quote"))
    page = clean(lead.get("website_text"))

    if not name or not quote:
        return (False, "Missing name or quote")
    if quote not in page:
        return (False, "Quote not found in page")
    if name not in quote:
        return (False, "Name not found in quote")

    return (True, "Website verification passed")

def is_india_profile(url):
    host = urlparse(url).netloc.lower()
    return host in ("in.linkedin.com", "www.linkedin.com", "linkedin.com")

def city_words(lead):
    words = []
    for city in lead.get("cities") or []:
        words += CITY_WORDS.get(city.lower(), [city.lower().split()[0]])
    return words

def verify_linked_person(person, lead):
    if not is_india_profile(person.get("source", "")):
        return (False, "Not an India profile")

    profile_text = f'{person.get("title", "")} {person.get("snippet", "")}'

    domain = get_domain(lead.get("website"))
    if domain and domain not in SHARED_DOMAINS:
        label = normalise_name(domain.split(".")[0])
        if label and len(label) >= 5 and label in (normalise_name(profile_text) or ""):
            return True, f"Profile Mentions {domain}"

    text = clean(profile_text)
    for word in city_words(lead):
        if word in text:
            return True, f"Profile mentions the company and {word}"

    return False, "no link to this business website or city"

def verifier(state):
    total = 0
    kept = 0
    for lead in state["leads"]:
        lead["business_verified"] = bool(lead.get("maps_url"))
        verified = []
        for person in lead.get("people") or []:
            if person.get("source") == "company website":
                ok , why = verify_website_person(person, lead)
            else:
                ok, why = verify_linked_person(person, lead)

            person["verified"] = ok
            person["check"] = why
            total += 1
            if ok:
                verified.append(person)
                kept += 1

        lead["contact"] = verified[0] if verified else None
        lead["backup_contact"] = verified[1] if len(verified) > 1 else None

    print(f"People checked: {total} | kept: {kept} | "
          f"rejected: {total - kept}")
    save_json("verified_leads", state["leads"])
    return state