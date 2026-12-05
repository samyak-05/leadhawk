from agent.utils import load_json
from agent.steps.industry_config import industry_config
from agent.steps.enricher import enricher

state = {"industry": "Repair and Servicing", "city": "Delhi NCR, Hyderabad"}
state = industry_config(state)
state["raw_businesses"] = load_json("raw_businesses")[:5]
state = enricher(state)

for l in state["leads"]:
    print("\n", l["name"])
    print("  pages:", len(l["pages_read"]), "| emails:", l["emails"])
    print("  owners:", l["owner_names"])
    print("  brand dealer:", l["is_brand_dealer"], "| doorstep:", l["is_doorstep_only"])
    print("  workers:", l["workers_estimate"], "-", l["workers_method"])