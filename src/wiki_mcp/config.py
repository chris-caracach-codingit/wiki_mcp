import json
from pathlib import Path

CONFIG_DIR = Path.home() / ".config" / "wiki-mcp"
CONFIG_FILE = CONFIG_DIR / "config.json"


def load() -> dict:
    if not CONFIG_FILE.exists():
        return {"wikis": {}, "active": None}
    return json.loads(CONFIG_FILE.read_text())


def save(cfg: dict) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(cfg, indent=2))


def active_wiki_path() -> Path:
    cfg = load()
    name = cfg["active"]
    if not name:
        raise ValueError("No active wiki. Use /wiki-switch to pick one.")
    path = cfg["wikis"].get(name)
    if not path:
        raise ValueError(f"Active wiki '{name}' is not registered.")
    return Path(path)
