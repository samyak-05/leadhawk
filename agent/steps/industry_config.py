import re
from pathlib import Path
import yaml
from agent.llm import ask_llm

CONFIG_DIR = Path("configs")
PROMPT_PATH = Path("prompts/industry_config.txt")

def slugify(text):
    """Convert text to a slug format."""
    text = text.lower()
    text = re.sub(r'[^a-z0-9]+', '-', text)
    return text.strip('-')

def industry_config(state):
    industry = state["industry"]
    path = CONFIG_DIR / f"{slugify(industry)}.yaml"

    if path.exists():
        with open(path, "r", encoding="utf-8") as f:
            state["config"] = yaml.safe_load(f)
            print(f"Loading config: {path}")
            return state

    prompt = PROMPT_PATH.read_text(encoding = "utf-8").replace("{industry}", industry)
    config = ask_llm(prompt)

    if not config or "sub_types" not in config:
        raise RuntimeError("Could not generate industry config")

    config["industry"] = industry

    CONFIG_DIR.mkdir(exist_ok = True)
    with open(path, "w", encoding = "utf-8") as f:
        yaml.safe_dump(config, f, allow_unicode=True, sort_keys=False)

    print(f"Created config: {path} (review it before running the finder)")
    state["config"] = config
    return state