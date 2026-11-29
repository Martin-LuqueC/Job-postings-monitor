"""Remembers which jobs were already emailed, using seen_jobs.json."""

import json
from datetime import date

from .config import ROOT

SEEN_FILE = ROOT / "seen_jobs.json"


def load_seen() -> dict[str, str]:
    """Returns {job key: date first sent}."""
    if not SEEN_FILE.exists():
        return {}
    with open(SEEN_FILE, encoding="utf-8") as f:
        return json.load(f)


def save_seen(seen: dict[str, str], new_keys: list[str]) -> None:
    today = date.today().isoformat()
    for key in new_keys:
        seen.setdefault(key, today)
    with open(SEEN_FILE, "w", encoding="utf-8") as f:
        json.dump(dict(sorted(seen.items())), f, indent=1, ensure_ascii=False)
        f.write("\n")
