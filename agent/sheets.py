import os
import csv
import gspread
from dotenv import load_dotenv
import agent.utils as utils

load_dotenv()
CREDS_PATH = os.getenv("GOOGLE_CREDS_PATH", "credentials.json")
SHEET_ID = os.getenv("SHEET_ID")

HEADERS = [
    "Rank", "Company name + website", "Type of business", "City and number of sites",
    "Approx. number of hands-on workers", "Hands-on work we could record",
    "Why this company", "Person to contact", "Backup contact", "Source",
    "First channel", "Opening email / DM", "Priority", "Checked by you", "Edited by hand",
    "Contact email", "Phone",
]

def person_text(person):
    if not person:
        return "Not found, use phone/whatsapp"
    return f'{person["name"]}, {person["title"]}' if person.get("title") else person["name"]

def lead_to_row(lead):
    contact = lead.get("contact")
    backup = lead.get("backup_contact")
    sources = [p.get("source") for p in (contact, backup) if p and p.get("source")]
    if lead.get("maps_url"):
        sources.append(lead["maps_url"])

    message = (f'Subject: {lead.get("subject", "")}\n\n{lead.get("email", "")}\n\n'
               f'--- LinkedIn DM ---\n{lead.get("dm", "")}')

    return [
        lead.get("rank"),
        f'{lead["name"]}\n{lead.get("website") or lead.get("maps_url") or ""}',
        lead.get("sub_type") or lead.get("category") or "",
        f'{", ".join(lead.get("cities") or [])}, {lead.get("branch_count", 1)} site(s)',
        f'~{lead.get("workers_estimate")} ({lead.get("workers_method", "")})',
        ", ".join(lead.get("tasks_to_film") or []),
        lead.get("why", ""),
        person_text(contact),
        person_text(backup) if backup else "",
        "\n".join(sources),
        lead.get("first_channel", ""),
        message,
        lead.get("priority", ""),
        "No",
        "No",
        lead.get("contact_email") or "",
        lead.get("phone") or "",
    ]


def save_csv(rows, path=None):
    path = path or utils.DATA_DIR / "final_leads.csv"
    utils.DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(HEADERS)
        writer.writerows(rows)
    print(f"Saved {path}")


def write_sheet(leads):
    rows = [lead_to_row(l) for l in leads]
    save_csv(rows)

    gc = gspread.service_account(filename=CREDS_PATH)
    ws = gc.open_by_key(SHEET_ID).sheet1
    ws.clear()
    ws.update(range_name="A1", values=[HEADERS] + rows)
    print(f"Sheet updated: https://docs.google.com/spreadsheets/d/{SHEET_ID}")