import os
import time
import random
import smtplib
from datetime import datetime
from email.message import EmailMessage

import requests
from dotenv import load_dotenv

from agent.utils import save_json

load_dotenv()
GMAIL = os.getenv("GMAIL_ADDRESS")
GMAIL_PASSWORD = os.getenv("GMAIL_APP_PASSWORD")
UNIPILE_KEY = os.getenv("UNIPILE_API_KEY")
UNIPILE_DSN = os.getenv("UNIPILE_DSN")
UNIPILE_ACCOUNT = os.getenv("UNIPILE_ACCOUNT_ID")
TEST_MODE = os.getenv("TEST_MODE", "true").lower() == "true"
TEST_EMAIL = os.getenv("TEST_EMAIL")
TEST_LINKEDIN_URL = os.getenv("TEST_LINKEDIN_URL")

def send_email(to, subject, body):
    msg = EmailMessage()
    msg["From"] = GMAIL
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)

    server = smtplib.SMTP("smtp.gmail.com", 587, timeout=60)
    server.starttls()
    server.login(GMAIL, GMAIL_PASSWORD)
    server.send_message(msg)
    try:
        server.quit()
    except Exception:
        pass

def linkedin_id_from_url(url):
    part = url.split("/in/")[-1]
    return part.split("/")[0].split("?")[0]

def send_linkedin_dm(profile_url, text):
    base = f"https://{UNIPILE_DSN}"
    headers = {"X-API-KEY": UNIPILE_KEY, "accept": "application/json"}
    user = requests.get(
        f"{base}/api/v1/users/{linkedin_id_from_url(profile_url)}",
        params = {"account_id" : UNIPILE_ACCOUNT}, headers = headers, timeout=30
    )
    user.raise_for_status()
    provider_id = user.json()["provider_id"]

    chat = requests.post(
        f"{base}/api/v1/chats",
        data={"account_id": UNIPILE_ACCOUNT, "attendees_ids": provider_id, "text": text},
        headers=headers, timeout=30,
    )

    chat.raise_for_status()

def sender(state, limit= 2):
    if TEST_MODE and (not TEST_EMAIL or not TEST_LINKEDIN_URL):
        raise RuntimeError("TEST_MODE is on but TEST_EMAIL / TEST_LINKEDIN_URL are not set")
    if not TEST_MODE:
        print("WARNING: TEST_MODE is off. Messages will go to REAL businesses.")
        if input("Type YES to continue: ") != "YES":
            return state
    leads = state["ranked_leads"][:limit]

    for lead in leads:
        contact = lead.get("contact") or {}
        if TEST_MODE:
            email_to , dm_to = TEST_EMAIL, TEST_LINKEDIN_URL
            subject = f'[TEST -> {lead["name"]}] {lead.get("subject", "")}'
        else:
            email_to = lead.get("contact_email")
            dm_to = contact.get("source", "")
            subject = lead.get("subject", "")

        print(f'Sending for #{lead.get("rank")} {lead["name"]}')

        if email_to and lead.get("email"):
            try:
                send_email(email_to, subject, lead["email"])
                lead["email_sent_at"] = datetime.now().isoformat()
                print(f"Email sent to : {email_to}")

            except Exception as e:
                print(f"Email failed because : {e}")

        if dm_to and "linkedin.com/in/" in dm_to and lead.get("dm"):
            try:
                send_linkedin_dm(dm_to, lead["dm"])
                lead["dm_sent_at"] = datetime.now().isoformat()
                print(f"DM sent to : {dm_to}")

            except Exception as e:
                print(f"  DM failed: {e}")

        lead["followups_sent"] = 0
        lead["replied"] = False
        time.sleep(random.uniform(5, 15) if TEST_MODE else random.uniform(30, 90))

    save_json("outreach_log", leads)
    return state