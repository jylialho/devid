"""Discover SSH keys and manage ssh-agent."""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass
class SSHKey:
    path: Path
    comment: str  # from .pub file, often an email or hostname

    @property
    def name(self) -> str:
        return self.path.name


def discover_keys(ssh_dir: Path | None = None) -> list[SSHKey]:
    """Find SSH private keys in ~/.ssh/ by looking for matching .pub files."""
    ssh_dir = ssh_dir or Path.home() / ".ssh"
    if not ssh_dir.is_dir():
        return []

    keys = []
    for pub in sorted(ssh_dir.glob("*.pub")):
        priv = pub.with_suffix("")
        if priv.is_file():
            comment = _read_pub_comment(pub)
            keys.append(SSHKey(path=priv, comment=comment))
    return keys


def _read_pub_comment(pub_path: Path) -> str:
    """Extract the comment field from a .pub key file."""
    try:
        parts = pub_path.read_text().strip().split(None, 2)
        return parts[2] if len(parts) >= 3 else ""
    except OSError:
        return ""


def ssh_add(key_path: Path) -> bool:
    """Add a key to the running ssh-agent."""
    result = subprocess.run(
        ["ssh-add", str(key_path)],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        print(f"ssh-add failed: {result.stderr.strip()}")
        return False
    return True


def ssh_agent_list() -> list[str]:
    """List fingerprints currently loaded in the agent."""
    result = subprocess.run(
        ["ssh-add", "-l"],
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        return []
    return result.stdout.strip().splitlines()
