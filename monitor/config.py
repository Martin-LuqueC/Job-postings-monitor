"""Reads config.yaml and companies.yaml."""

from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent


def load_yaml(name: str) -> dict:
    with open(ROOT / name, encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def load_settings() -> dict:
    return load_yaml("config.yaml")


def load_companies() -> list[dict]:
    return load_yaml("companies.yaml").get("companies", [])
