import os
import re
import requests
from dotenv import load_dotenv

from agent.utils import save_json, load_json
from agent.steps.finder import get_domain, normalise_name, SHARED_DOMAINS

load_dotenv()
SERPER_KEY = os.getenv("SERPER_API_KEY")
HUNTER_KEY = os.getenv("HUNTER_API_KEY")
HUNTER_LIMIT = 40

TITLE_PRIORITY = ["founder", "owner", "proprietor", "director", "ceo", "partner", "manager"]
GENERIC_EMAIL_STARTS = ["info", "support", "contact", "care", "wecare", "customer",
                        "help", "service", "sales", "jobs", "hr", "grievance"]


def company_name(lead):
    parts = [p.strip() for p in re.split(r"\||\s[-–]\s|\(", lead["name"]) if p.strip()]
    if not parts:
        return lead["name"]
    if lead.get("is_brand_dealer") and len(parts) > 1:
        return parts[-1]
    return parts[0]


def search_google(query):
    response = requests.post(
        "https://google.serper.dev/search",
        headers={"X-API-KEY": SERPER_KEY, "Content-Type": "application/json"},
        json={"q": query, "gl": "in", "num": 10},
        timeout=30,
    )
    response.raise_for_status()
    return response.json().get("organic", [])


def parse_profile(result):
    link = result.get("link", "")
    title = result.get("title", "")
    if not link or not title:
        return None
    if "linkedin.com/in/" not in link:
        return None

    title = re.sub(r"\s*[|\-–]\s*LinkedIn.*$", "", title)
    parts = re.split(r"\s[-–]\s", title)

    name = parts[0].strip()
    job_title = " - ".join(parts[1:]).strip()
    if not name:
        return None

    return {
        "name": name,
        "title": job_title,
        "linkedin_url": link,
        "snippet": result.get("snippet", ""),
    }


def mentions_company(profile, company):
    target = normalise_name(company)
    text = normalise_name(f'{profile["title"]} {profile["snippet"]}')
    return bool(target) and bool(text) and target in text


def title_rank(title):
    title = (title or "").lower()
    for i, word in enumerate(TITLE_PRIORITY):
        if word in title:
            return i
    return len(TITLE_PRIORITY)


def find_linkedin_people(lead):
    company = company_name(lead)
    query = (f'site:linkedin.com/in ("founder" OR "owner" OR "director" OR "proprietor") '
             f'"{company}"')

    profiles = [parse_profile(r) for r in search_google(query)]
    profiles = [p for p in profiles if p and mentions_company(p, company)]
    profiles.sort(key=lambda p: title_rank(p["title"]))
    return profiles


def best_email(emails):
    if not emails:
        return None
    for email in emails:
        local = email.split("@")[0]
        if not any(local.startswith(g) for g in GENERIC_EMAIL_STARTS):
            return email
    return emails[0]


def hunter_email(domain, full_name):
    try:
        r = requests.get(
            "https://api.hunter.io/v2/email-finder",
            params={"domain": domain, "full_name": full_name, "api_key": HUNTER_KEY},
            timeout=20,
        )
        r.raise_for_status()
        return (r.json().get("data") or {}).get("email")
    except Exception as e:
        print(f"  Hunter failed: {e}")
        return None


def contacts(state):
    done = {(l.get("maps_cid") or l["name"]): l for l in (load_json("contact_leads") or [])}
    hunter_used = 0
    out = []
    leads = state["leads"]

    for i, lead in enumerate(leads, 1):
        key = lead.get("maps_cid") or lead["name"]
        if key in done:
            out.append(done[key])
            continue
        print(f"[{i}/{len(leads)}] {lead['name']}")

        people = []
        for o in lead.get("owner_names") or []:
            if isinstance(o, dict) and o.get("name"):
                people.append({"name": o["name"], "title": o.get("title") or "",
                               "source": "company website", "quote": o.get("quote", "")})

        try:
            for p in find_linkedin_people(lead):
                people.append({"name": p["name"], "title": p["title"],
                               "source": p["linkedin_url"], "snippet": p["snippet"]})
        except Exception as e:
            print(f"  LinkedIn search failed: {e}")

        seen, unique = set(), []
        for p in people:
            k = p["name"].lower()
            if k not in seen:
                seen.add(k)
                unique.append(p)

        print(f"  people found: {[p['name'] for p in unique]}")
        lead["people"] = unique
        lead["contact"] = unique[0] if unique else None
        lead["backup_contact"] = unique[1] if len(unique) > 1 else None

        emails = lead.get("emails") or []
        domain = get_domain(lead.get("website"))
        if lead.get("is_brand_dealer") and domain:
            emails = [e for e in emails if not e.endswith("@" + domain)]
        email = best_email(emails)

        if (not email and lead["contact"] and domain and domain not in SHARED_DOMAINS
                and hunter_used < HUNTER_LIMIT and not lead.get("is_brand_dealer")):
            email = hunter_email(domain, lead["contact"]["name"])
            hunter_used += 1
        lead["contact_email"] = email

        out.append(lead)
        if i % 10 == 0:
            save_json("contact_leads", out)

    save_json("contact_leads", out)
    print(f"Hunter credits used: {hunter_used}")
    state["leads"] = out
    return state