import json
from pathlib import Path

DATA_DIR = Path("data")

def save_json(name, data):
    path = DATA_DIR / f"{name}.json"
    DATA_DIR.mkdir(parents=True, exist_ok=True)

    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent = 2, ensure_ascii=False)

    print(f"Saved {path}")

def load_json(name):
    path = DATA_DIR / f"{name}.json"

    if not path.exists():
        return None

    with open(path , "r", encoding="utf-8") as f:
        data = json.load(f)

    return data
