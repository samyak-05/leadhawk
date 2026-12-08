import os
import imaplib
import argparse
from datetime import datetime
from pathlib import Path

from dotenv import load_dotenv

import agent.utils as utils
from agent.steps.industry_config import slugify
from agent.steps.sender import send_email, TEST_MODE, TEST_EMAIL

load_dotenv()
GMAIL = os.getenv("GMAIL_ADDRESS")
GMAIL_PASSWORD = os.getenv("GMAIL_APP_PASSWORD")
FOLLOWUP_AFTER = [3, 7]


def has_replied(from_address, subject):
    clean_subject = subject.replace('"', "")[:60]
    with imaplib.IMAP4_SSL("imap.gmail.com") as box:
        box.login(GMAIL, GMAIL_PASSWORD)
        box.select("INBOX")
        status, data = box.search(None, f'(FROM "{from_address}" SUBJECT "Re: {clean_subject}")')
        return status == "OK" and bool(data[0].split())


def build_followup_body(lead, n):
    sent = datetime.fromisoformat(lead["email_sent_at"])
    when = sent.strftime("%A, %d %B")
    text = lead.get(f"followup_{n + 1}") or ""

    return (f"Following up on my email from {when}.\n\n{text}\n\n"
            f"Best,\nSamyak, Partnerships, Human Archive")


def followup(demo=False):
    leads = utils.load_json("outreach_log") or []
    if not leads:
        print("No outreach_log found. Run run.py with --send first.")
        return

    for lead in leads:
        if not lead.get("email_sent_at") or lead.get("replied") or lead.get("followups_sent", 0) >= 2:
            continue

        to = TEST_EMAIL if TEST_MODE else lead.get("contact_email")
        subject = lead.get("subject", "")
        sent_subject = f'[TEST -> {lead["name"]}] {subject}' if TEST_MODE else subject

        try:
            if has_replied(to, sent_subject):
                lead["replied"] = True
                print(f'{lead["name"]}: replied → stop')
                continue
        except Exception as e:
            print(f"  reply check failed: {e}")

        elapsed = datetime.now() - datetime.fromisoformat(lead["email_sent_at"])
        elapsed = elapsed.total_seconds() / (60 if demo else 86400)
        n = lead.get("followups_sent", 0)

        if elapsed >= FOLLOWUP_AFTER[n]:
            try:
                send_email(to, f"Re: {sent_subject}", build_followup_body(lead, n))
                lead["followups_sent"] = n + 1
                print(f'{lead["name"]}: follow-up {n + 1} sent')
            except Exception as e:
                print(f"  follow-up failed: {e}")
        else:
            unit = "min" if demo else "days"
            print(f'{lead["name"]}: not due yet ({elapsed:.1f} of {FOLLOWUP_AFTER[n]} {unit})')

    utils.save_json("outreach_log", leads)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Send due follow-ups, stop on reply")
    parser.add_argument("--industry", required=True)
    parser.add_argument("--city", required=True)
    parser.add_argument("--demo", action="store_true", help="count minutes instead of days")
    args = parser.parse_args()

    utils.DATA_DIR = Path("data") / f"{slugify(args.industry)}__{slugify(args.city)}"
    followup(demo=args.demo)