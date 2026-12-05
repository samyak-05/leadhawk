import re
from pathlib import Path
from urllib.parse import urlparse
import requests
from bs4 import BeautifulSoup
from agent.llm import ask_llm
from agent.utils import save_json, load_json
from agent.steps.finder import get_domain, SHARED_DOMAINS

PROMPT_PATH = Path("prompts/enrich.txt")
EXTRA_PAGES = ["about", "about-us", "contact", "contact-us"]
MAX_CHARS = 6000
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120 Safari/537.36"}

EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
JUNK_EMAIL_PARTS = ["example.", "sentry", "wixpress", ".png", ".jpg", ".webp",
                    "domain.com", "email.com", "yourname"]

def fetch_page(url):
    try:
        r = requests.get(url, headers=HEADERS, timeout = 10)
        if r.status_code == 200 and "text/html" in r.headers.get("Content-Type", ""):
            return r.text
    except Exception as e:
        pass 
    return None

def html_to_text(html):
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "noscript", "svg"]):
        tag.decompose()
    return re.sub(r"\s+", " ",soup.get_text(" ")).strip()

def find_emails(html):
    found = {e.lower() for e in EMAIL_RE.findall(html)}
    return {e for e in found if not any (j in e for j in JUNK_EMAIL_PARTS)}

def read_website(url):
    if "://" not in url:
        url = "http://" + url
    parsed = urlparse(url)
    root = f"{parsed.scheme}://{parsed.netloc}"

    home = fetch_page(url)
    if not home:
        return "", [], []          # site is down → don't try other pages

    texts, emails, pages = [html_to_text(home)], find_emails(home), [url]

    for page in EXTRA_PAGES:
        if len(pages) >= 3:
            break
        html = fetch_page(f"{root}/{page}")
        if html:
            texts.append(html_to_text(html))
            emails |= find_emails(html)
            pages.append(f"{root}/{page}")

    return " ".join(texts)[:MAX_CHARS], sorted(emails), pages

def enrich_one(business, template, typical_workers):
    lead = dict(business)
    lead.update({
        "website_text": "",
        "pages_read": [],
        "emails": [],
        "owner_names": [],
        "services": [],
        "technicians_mentioned": None,
        "is_brand_dealer": business.get("is_authorised", False),
        "is_doorstep_only": business.get("is_doorstep", False),
    })

    domain = get_domain(business.get("website"))
    if domain and domain not in SHARED_DOMAINS:
        text, emails, pages = read_website(business["website"])
        lead["website_text"] = text            # the verifier needs this later
        lead["emails"] = emails
        lead["pages_read"] = pages

        if text:
            prompt = (template.replace("{name}", business["name"])
                              .replace("{category}", business.get("category") or "")
                              .replace("{text}", text))
            info = ask_llm(prompt) or {}

            lead["owner_names"] = info.get("owner_names") or []
            lead["services"] = info.get("services") or []
            lead["technicians_mentioned"] = info.get("technician_count")
            lead["is_brand_dealer"] = lead["is_brand_dealer"] or bool(info.get("is_brand_dealer"))
            lead["is_doorstep_only"] = lead["is_doorstep_only"] or bool(info.get("is_doorstep_only"))

            stated = info.get("branch_count")
            if isinstance(stated, int) and stated > lead["branch_count"]:
                lead["branch_count"] = stated

    # worker estimate (+ how it was estimated, for the Sheet)
    if isinstance(lead["technicians_mentioned"], int) and lead["technicians_mentioned"] > 0:
        lead["workers_estimate"] = lead["technicians_mentioned"]
        lead["workers_method"] = "stated on website"
    else:
        lead["workers_estimate"] = lead["branch_count"] * typical_workers
        lead["workers_method"] = (f'{lead["branch_count"]} site(s) x ~{typical_workers} '
                                  f'technicians typical for this type')
    return lead

def enricher(state):
    template = PROMPT_PATH.read_text(encoding="utf-8")
    typical = {s["name"]: s.get("typical_hands_on_workers_per_site", 3)
               for s in state["config"]["sub_types"]}

    done = {(l.get("maps_cid") or l["name"]): l for l in (load_json("leads") or [])}
    businesses = state["raw_businesses"]
    leads = []

    for i, b in enumerate(businesses, 1):
        key = b.get("maps_cid") or b["name"]
        if key in done:
            leads.append(done[key])
            continue

        print(f"[{i}/{len(businesses)}] {b['name']}")
        leads.append(enrich_one(b, template, typical.get(b.get("sub_type"), 3)))

        if i % 10 == 0:
            save_json("leads", leads)          # progress checkpoint

    save_json("leads", leads)
    state["leads"] = leads
    return state