import yaml
from agent.steps.industry_config import industry_config

state = {"industry": "Repair and Servicing", "city": "Delhi NCR"}
state = industry_config(state)
print(yaml.safe_dump(state["config"], allow_unicode=True, sort_keys=False))