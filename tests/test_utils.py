from agent.utils import save_json, load_json

save_json("test", {"name": "Raj Mobile Repair", "city": "Delhi", "note": "₹ test"})
print(load_json("test"))
print(load_json("missing"))