from agent.utils import save_json
from agent.steps.contacts import title_rank

TOP_N = 50

def score_lead(lead):
    score = 0

    branches = lead.get("branch_count") or 1
    workers = lead.get("workers_estimate") or 0
    reviews = lead.get("review_count") or 0
    contact = lead.get("contact")
    email = lead.get("contact_email")

    score += 25 if branches >= 6 else 15 if branches >= 2 else 5
    score += 25 if workers > 15 else 15 if workers >= 5 else 5

    if lead.get("is_brand_dealer"):
        score += 5
    elif contact and title_rank(contact.get("title")) <= 2:
        score += 20
    else:
        score += 10

    if contact and email:
        score += 20
    elif contact or email:
        score += 10
    elif lead.get("phone"):
        score += 5

    score += 10 if reviews > 500 else 5  if reviews > 100 else 0

    if lead.get("is_doorstep_only"):
        score -=30

    return max(score, 0)

def priority(score):
    return "High" if score >= 70 else "Medium" if score >= 45 else "Low"

def first_channel(lead):
    contact = lead.get("contact")
    if contact and "linkedin.com" in (contact.get("source") or ""):
        return "LinkedIn"
    if lead.get("contact_email"):
        return "Email"
    return "Phone / WhatsApp"

def why_company(lead):
    parts = []
    b = lead.get("branch_count") or 1
    parts.append(f"{b} sites" if b > 1 else "single site")
    parts.append(f'~{lead.get("workers_estimate")} hands-on workers')
    if (lead.get("review_count") or 0) > 100:
        parts.append(f'{lead["review_count"]} Google reviews (busy)')
    contact = lead.get("contact")
    if contact:
        parts.append(f'{contact.get("title") or "decision-maker"} reachable')
    else:
        parts.append("owner not yet identified")
    if lead.get("is_brand_dealer"):
        parts.append("brand dealer: may need brand approval")
    return ", ".join(parts)

def ranker(state):
    tasks = {s["name"]: s.get("tasks_to_film", []) for s in state["config"]["sub_types"]}

    for lead in state["leads"]:
        lead["score"] = score_lead(lead)
        lead["priority"] = priority(lead["score"])
        lead["first_channel"] = first_channel(lead)
        lead["why"] = why_company(lead)
        lead["tasks_to_film"] = tasks.get(lead.get("sub_type"), [])

    ranked = sorted(state["leads"], key=lambda l: l["score"], reverse=True)[:TOP_N]
    for i, lead in enumerate(ranked, 1):
        lead["rank"] = i

    high = sum(1 for l in ranked if l["priority"] == "High")
    print(f"Ranked {len(ranked)} leads | High: {high}")
    save_json("ranked_leads", ranked)
    state["ranked_leads"] = ranked
    return state