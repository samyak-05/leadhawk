# LeadHawk

An AI agent that turns an **industry + city** into a ranked, verified list of real businesses and the right person to contact, then sends the first email and LinkedIn DM and follows up.

Built for the Human Archive BD Intern assessment. Human Archive films skilled, hands-on work from the worker's point of view, so the agent looks for businesses that (1) do real hands-on work on their own premises, (2) have enough workers or sites, and (3) can say yes quickly.

**Industry run:** Repair and Servicing · **Cities:** Delhi NCR, Hyderabad

| Deliverable | Link |
|---|---|
| Lead sheet (48 verified businesses) | [Open sheet](https://docs.google.com/spreadsheets/d/1y6RLL2N29Uio1bqPoBVov2ybxiw5FjVkqSzbDfngk3I/edit?gid=0#gid=0) |
| Demo video | [Watch on Loom](https://www.loom.com/share/fc2fd3d6f45144ac9fbb515ef30da9c2) |
| Write-up | [Open write-up](https://docs.google.com/document/d/1zFZuVqPf3u45EhJiWRvWm7yEEdWf_w5IIYY8aPmT-1Y/edit?usp=sharing) |

---

## How it works

```
industry + city
   │
   ▼
1. industry_config   LLM writes a search plan (sub-types, Maps queries, tasks to film,
                     typical workers per site, decision-maker titles), saved as YAML
                     so a person can review or edit it
2. finder            Google Maps search (Serper) for every query × city, filters to
                     Indian addresses, merges duplicate listings into one business
                     (key: website → phone → name+city) and counts branches
3. enricher          reads each business's homepage + about/contact pages; emails by
                     regex, owner names (with exact quotes), staff/branch counts and
                     brand-dealer / doorstep flags by LLM; estimates hands-on workers
4. contacts          Google search for LinkedIn profiles of founders/owners; Hunter.io
                     only as a fallback for emails
5. verifier          keeps a person only if they can be tied to THIS business:
                     website names must match a quote found on the page; LinkedIn
                     profiles must be in India, have a decision-maker title, and
                     mention the business's website or city. Bad emails are dropped.
6. ranker            fixed 100-point score → priority (High/Medium/Low), first channel,
                     "why this company", tasks to film; keeps the top 50
7. writer            LLM writes a short email, LinkedIn DM and two follow-ups per lead
8. sheet             writes all columns to Google Sheets (+ CSV backup)
9. sender            (only with --send N) sends email via Gmail and DM via Unipile
10. followup         day 3 and day 7 follow-ups; stops on any reply (checked via IMAP)
```

### Ranking (100 points)

| Signal | Points |
|---|---|
| Branches: 1 → 5, 2–5 → 15, 6+ → 25 | 25 |
| Hands-on workers: <5 → 5, 5–15 → 15, >15 → 25 | 25 |
| Fast decision: brand dealer → 5, owner-level contact → 20, otherwise → 10 | 20 |
| Reachable: contact + email → 20, one of them → 10, phone only → 5 | 20 |
| Busy: >500 Google reviews → 10, >100 → 5 | 10 |
| Doorstep-only service (nothing to film on site) | −30 |

High ≥ 70 · Medium 45–69 · Low < 45. A fixed formula (not an LLM) so every rank can be explained.

---

## Results for this run

| Stage | Number |
|---|---|
| Google Maps searches | 36 (6 sub-types × 3 queries × 2 cities) |
| Raw listings → Indian listings | 720 → 703 |
| Unique businesses kept | 80 |
| Candidate contacts found | 60 |
| Contacts kept after verification | 21 (39 rejected) |
| Bad emails replaced or removed | 7 |
| Leads ranked by the agent | 50 |
| **Manual check: right first time / fixed / removed** | **38 / 10 / 2** |
| **Final sheet** | **48 businesses, all checked by hand** |

Every row in the sheet has a Google Maps link as its source, and the "Checked by you" and "Edited by hand" columns record what I verified or changed.

---

## Setup

Requires Python 3.11+.

```bash
git clone <this repo>
cd LeadHawk
uv venv                       # or: python -m venv .venv
.venv\Scripts\activate        # Windows  (macOS/Linux: source .venv/bin/activate)
uv pip install -r requirements.txt
copy .env.example .env        # macOS/Linux: cp .env.example .env
```

Fill in `.env`:

| Key | Where to get it | Used for |
|---|---|---|
| `GROQ_API_KEY`, `GROQ_MODEL` | console.groq.com (free tier) | LLM: config, website reading, messages |
| `SERPER_API_KEY` | serper.dev (2,500 free queries) | Google Maps + Google search |
| `HUNTER_API_KEY` | hunter.io (free plan) | Email fallback |
| `GMAIL_ADDRESS`, `GMAIL_APP_PASSWORD` | Google Account → Security → App passwords | Sending email + reading replies |
| `UNIPILE_API_KEY`, `UNIPILE_DSN`, `UNIPILE_ACCOUNT_ID` | unipile.com (7-day trial), connect a LinkedIn account | Sending LinkedIn DMs |
| `GOOGLE_CREDS_PATH`, `SHEET_ID` | Google Cloud service account JSON; share the sheet with its email as Editor | Writing the Google Sheet |
| `TEST_MODE` | `true` (default) | Sends every message to the test addresses below |
| `TEST_EMAIL`, `TEST_LINKEDIN_URL` | your own email and a LinkedIn 1st-degree connection | Where test messages go |

---

## Usage

```bash
# Build the lead sheet (sends nothing)
python run.py --industry "Repair and Servicing" --city "Delhi NCR, Hyderabad"

# Same, then send outreach for the top N leads (asks for confirmation first)
python run.py --industry "Repair and Servicing" --city "Delhi NCR, Hyderabad" --send 1

# Start over for this industry + city (clears cached data)
python run.py --industry "Repair and Servicing" --city "Delhi NCR, Hyderabad" --fresh

# Send any follow-ups that are due (run once a day, e.g. Task Scheduler / cron)
python -m agent.steps.followup --industry "Repair and Servicing" --city "Delhi NCR, Hyderabad"

# Demo timing: follow-ups after 1 and 3 minutes instead of 3 and 7 days
python -m agent.steps.followup --industry "Repair and Servicing" --city "Delhi NCR, Hyderabad" --demo
```

**New industry:** just change the arguments, e.g. `--industry "Scientific Labs" --city "Hyderabad"`. The agent generates a new config in `configs/` (review it once) and uses its own data folder, so runs never mix.

**Safety:** with `TEST_MODE=true`, every email and DM goes to `TEST_EMAIL` / `TEST_LINKEDIN_URL`, with the real company name in the subject. With `TEST_MODE=false`, the sender asks you to type `YES` before anything reaches a real business.

---

## Project structure

```
LeadHawk/
├── run.py                     # runs the whole pipeline (--send, --fresh)
├── agent/
│   ├── llm.py                 # Groq wrapper: JSON mode, retries with backoff
│   ├── utils.py               # save/load JSON cache (per-run folder)
│   ├── sheets.py              # Google Sheets export + CSV backup
│   └── steps/
│       ├── industry_config.py
│       ├── finder.py
│       ├── enricher.py
│       ├── contacts.py
│       ├── verifier.py
│       ├── ranker.py
│       ├── writer.py
│       ├── sender.py
│       └── followup.py
├── prompts/                   # industry_config.txt, enrich.txt, writer.txt
├── configs/                   # generated, human-reviewed industry plans (YAML)
├── tests/                     # step-by-step checks (see below)
├── data/                      # cached results per industry+city (gitignored)
├── Difficulties.md            # problems I hit and how I fixed them
└── .env.example
```

## Design choices

- **Facts from code, words from the LLM.** Emails come from regex on the real page, businesses from Google Maps, and every LLM-extracted name must come with an exact quote that the verifier finds on the page. The LLM is never trusted to produce a name, number or email on its own.
- **No contact is better than a wrong one.** Unverifiable people are dropped, and those businesses get phone / WhatsApp / email as the first channel instead.
- **Resumable and cheap to re-run.** Each step caches its output, so a crash or a rate limit never loses work, and changing later steps never repeats paid API calls.
- **Human in the loop where it matters:** the industry config is reviewed once, and sending needs an explicit `--send N` plus confirmation.

## Known limitations

- Branch and staff numbers read from websites are sometimes company-wide (other states or countries) or mean something else (e.g. "9 service centres" read as 9 technicians). These were caught in the manual check.
- Generic business names (e.g. "Care Computers") can match owners of unrelated shops with the same name; the verifier's website-name check is weak when the domain *is* the generic name.
- The worker estimate (sites × typical technicians) undercounts busy single-site workshops.
- LinkedIn replies are not checked automatically yet (email replies are).
- Groq's free tier allows ~200k tokens/day per model, which is about one full 80-business run.

## Tests

`tests/` holds the checks I used while building each step. `test_grouping.py` runs offline on fake data; the others call live APIs and use credits.

```bash
python -m tests.test_grouping
```

---

## Tools used

| Tool | Used for |
|---|---|
| Python | Everything |
| Groq (gpt-oss models) | Search plan, website reading, message writing |
| Serper.dev | Google Maps and Google search results |
| Hunter.io | Email fallback |
| Gmail SMTP + IMAP | Sending email, detecting replies |
| Unipile | Sending LinkedIn DMs |
| Google Sheets API (gspread) | Output sheet |
| Claude (Anthropic) | Coding assistant (see below) |

## Note on AI assistance

I used **Claude** as a coding assistant throughout this project, mainly whenever I got stuck. The core logic and decisions are mine: the step-by-step pipeline, the deduplication rules, the verification checks, the scoring, the prompts, and all debugging against real data (finding and fixing issues like US results from "near me" queries, fake chains from shared domains, wrong contacts with generic business names, and misread website numbers). Where I couldn't get the code working myself, I used Claude to help write or fix it. The **test files** and the **orchestration in `run.py`** (the step runner, per-run folders and command-line options) were written by Claude. Every output in the final sheet was reviewed and checked by me by hand.