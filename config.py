"""Settings storage. Everything is saved in a hidden folder in your home directory."""
import json
from pathlib import Path

APP_NAME = "PDF Reference Assistant"
DATA_DIR = Path.home() / ".pdf_reference_assistant"
CONFIG_FILE = DATA_DIR / "config.json"
DB_FILE = DATA_DIR / "index.db"

DEFAULTS = {
    "api_key": "",
    "model": "claude-sonnet-5-5",
    "pdf_folder": "",
    "top_k": 8,
    "offline": True,
}


def load_config():
    cfg = dict(DEFAULTS)
    try:
        cfg.update(json.loads(CONFIG_FILE.read_text(encoding="utf-8")))
    except Exception:
        pass
    return cfg


def save_config(cfg):
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
