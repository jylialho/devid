"""Persistent config for identity-to-key mappings."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

CONFIG_DIR = Path.home() / ".config" / "devid"
CONFIG_FILE = CONFIG_DIR / "config.json"


@dataclass
class Identity:
    key: str  # path to SSH private key
    name: str = ""
    email: str = ""


@dataclass
class Config:
    identities: list[Identity] = field(default_factory=list)

    def find_by_key(self, key_path: str) -> Identity | None:
        for ident in self.identities:
            if ident.key == key_path:
                return ident
        return None

    def set_identity(self, key_path: str, name: str, email: str) -> None:
        existing = self.find_by_key(key_path)
        if existing:
            existing.name = name
            existing.email = email
        else:
            self.identities.append(Identity(key=key_path, name=name, email=email))


def load_config() -> Config:
    if not CONFIG_FILE.exists():
        return Config()
    try:
        data = json.loads(CONFIG_FILE.read_text())
        identities = [Identity(**i) for i in data.get("identities", [])]
        return Config(identities=identities)
    except (json.JSONDecodeError, TypeError, KeyError):
        return Config()


def save_config(config: Config) -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    data = {"identities": [asdict(i) for i in config.identities]}
    CONFIG_FILE.write_text(json.dumps(data, indent=2) + "\n")
