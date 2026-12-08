import argparse
import shutil
from pathlib import Path

import agent.utils as utils
from agent.steps.industry_config import industry_config, slugify
from agent.steps.finder import finder
from agent.steps.enricher import enricher
from agent.steps.contacts import contacts
from agent.steps.verifier import verifier
from agent.steps.ranker import ranker
from agent.steps.writer import writer
from agent.steps.sender import sender
from agent.sheets import write_sheet

STEPS = [industry_config, finder, enricher, contacts, verifier, ranker, writer]


def main():
    parser = argparse.ArgumentParser(description="LeadHawk: find, verify, rank and contact businesses")
    parser.add_argument("--industry", required=True, help='e.g. "Repair and Servicing"')
    parser.add_argument("--city", required=True, help='comma-separated, e.g. "Delhi NCR, Hyderabad"')
    parser.add_argument("--send", type=int, default=0, help="how many top leads to contact (0 = none)")
    parser.add_argument("--fresh", action="store_true", help="delete cached data for this run and start over")
    args = parser.parse_args()

    utils.DATA_DIR = Path("data") / f"{slugify(args.industry)}__{slugify(args.city)}"
    if args.fresh and utils.DATA_DIR.exists():
        shutil.rmtree(utils.DATA_DIR)
        print("Cleared cached data, starting fresh")
    print(f"Run folder: {utils.DATA_DIR}")

    state = {"industry": args.industry, "city": args.city}
    for step in STEPS:
        print(f"\n=== {step.__name__} ===")
        state = step(state)

    print("\n=== sheet ===")
    write_sheet(state["ranked_leads"])

    if args.send > 0:
        input(f"\nAbout to send outreach for the top {args.send} lead(s). "
              f"Press Enter to continue, or Ctrl+C to stop...")
        sender(state, limit=args.send)


if __name__ == "__main__":
    main()