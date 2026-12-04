from agent.steps.industry_config import industry_config
from agent.steps.finder import finder

state = {"industry": "Repair and Servicing", "city": "Delhi NCR, Hyderabad"}
state = industry_config(state)
state = finder(state)

print("\nTop 15:")
for b in state["raw_businesses"][:15]:
    print(f'{b["branch_count"]:>3} branches | {b["review_count"]:>6} reviews | '
          f'{b["name"]} | {", ".join(b["cities"])} | {b["sub_type"]}')