from pathlib import Path

from agent.llm import ask_llm
from agent.utils import save_json, load_json

PROMPT_PATH = Path("prompts/writer.txt")
MESSAGE_KEYS = ["subject", "email", "dm", "followup_1", "followup_2"]

def build_prompt(template, lead):
    contact = lead.get("contact") or {}
    values = {
        "{company}" : lead["name"],
        "{sub_type}" : lead["sub_type"] or "",
        "{city}" : ", ".join(lead.get("cities") or []),
        "{branches}" : str(lead.get("branch_count") or 1),
        "{tasks}": ", ".join((lead.get("tasks_to_film") or [])[:2]),
        "{contact_name}": contact.get("name") or "unknown",
        "{contact_title}": contact.get("title") or "unknown",
    }

    for key, value in values.items():
        template = template.replace(key, value)
    return template

def writer(state):
    template = PROMPT_PATH.read_text(encoding="utf-8")
    leads = state["ranked_leads"]

    cached = {(l.get("maps_cid") or l["name"]): l for l in (load_json("final_leads") or [])}

    for i, lead in enumerate(leads, 1):
        old = cached.get(lead.get("maps_cid") or lead["name"])
        if old and old.get("email"):
            for key in MESSAGE_KEYS:
                lead[key] = old.get(key, "")
            continue

        print(f"[{i}/{len(leads)}] writing for {lead['name']}")
        messages = ask_llm(build_prompt(template, lead)) or {}
        for key in MESSAGE_KEYS:
            lead[key] = messages.get(key) or ""

        if i % 10 == 0:
            save_json("final_leads", leads)

    save_json("final_leads", leads)
    state["ranked_leads"] = leads
    return state