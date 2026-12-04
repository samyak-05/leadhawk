import json
from agent.steps.finder import search_maps

results = search_maps("mobile repair shop in Delhi")
print("Results:", len(results))
print(json.dumps(results[0], indent=2, ensure_ascii=False))