"""Git identity management."""

from __future__ import annotations

import subprocess


def set_git_identity(name: str, email: str, scope: str = "--global") -> bool:
    """Set git user.name and user.email."""
    for key, value in [("user.name", name), ("user.email", email)]:
        result = subprocess.run(
            ["git", "config", scope, key, value],
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            print(f"git config failed: {result.stderr.strip()}")
            return False
    return True


def get_git_identity(scope: str = "--global") -> tuple[str, str]:
    """Get current git user.name and user.email."""
    name = _git_config_get("user.name", scope)
    email = _git_config_get("user.email", scope)
    return name, email


def _git_config_get(key: str, scope: str) -> str:
    result = subprocess.run(
        ["git", "config", scope, key],
        capture_output=True,
        text=True,
    )
    return result.stdout.strip() if result.returncode == 0 else ""
