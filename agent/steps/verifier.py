import re
from urllib.parse import urlparse

from agent.utils import save_json
from agent.steps.finder import get_domain, normalise_name, SHARED_DOMAINS

CITY_WORDS = {
    "delhi ncr": ["delhi", "noida", "gurgaon", "gurugram", "ghaziabad", "faridabad", "ncr"],
    "hyderabad": ["hyderabad", "secunderabad", "telangana"],
}

DECISION_WORDS = ["founder", "owner", "proprietor", "director", "ceo", "partner", "manager"]
FREE_MAIL = ("gmail.com", "yahoo.com", "yahoo.in", "outlook.com", "hotmail.com", "rediffmail.com")
BAD_EMAIL_STARTS = ("abuse", "hr", "jobs", "exports", "grievance")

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

    title = (person.get("title") or "").lower()
    if not any(w in title for w in DECISION_WORDS):
        return False, "not a decision-maker title"

    short = normalise_name(re.split(r"\||\s[-–]\s|\(", lead["name"])[0])
    if short and short in (normalise_name(person.get("name")) or ""):
        return False, "company page, not a person"

    profile_text = f'{person.get("title", "")} {person.get("snippet", "")}'

    domain = get_domain(lead.get("website"))
    if domain and domain not in SHARED_DOMAINS:
        label = normalise_name(domain.split(".")[0])
        if label and len(label) >= 5 and label in (normalise_name(profile_text) or ""):
            return True, f"Profile Mentions {domain}"

    text = clean(profile_text)
    for word in city_words(lead):
        if re.search(rf"\b{re.escape(word)}\b", text):
            return True, f"profile mentions the company and {word}"

    return False, "no link to this business's website or city"

def email_ok(email, lead):
    if not email:
        return False
    local, _, domain = email.lower().partition("@")
    if local.startswith(BAD_EMAIL_STARTS):
        return False
    site = get_domain(lead.get("website")) or ""
    return domain in FREE_MAIL or bool(site and (domain == site or site.endswith("." + domain)))

def verifier(state):
    total = 0
    kept = 0
    emails_removed = 0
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

        if not email_ok(lead.get("contact_email"), lead):
            if lead.get("contact_email"):
                emails_removed += 1
            good = [e for e in lead.get("emails") or [] if email_ok(e, lead)]
            lead["contact_email"] = good[0] if good else None

    print(f"People checked: {total} | kept: {kept} | "f"rejected: {total - kept}")
    print(f"Emails replaced or removed: {emails_removed}")
    save_json("verified_leads", state["leads"])
    return state