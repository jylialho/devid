"""CLI entry point for devid."""

from __future__ import annotations

import argparse
import sys

from devid.config import load_config, save_config
from devid.git import get_git_identity, set_git_identity
from devid.ssh import discover_keys, ssh_add


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="devid",
        description="SSH agent and git identity selector",
    )
    sub = parser.add_subparsers(dest="command")

    # devid list
    sub.add_parser("list", aliases=["ls"], help="List discovered SSH keys and saved identities")

    # devid set <key> <name> <email>
    p_set = sub.add_parser("set", help="Associate name/email with an SSH key")
    p_set.add_argument("key", help="SSH key name or path (e.g. id_ed25519)")
    p_set.add_argument("name", help="Git user.name")
    p_set.add_argument("email", help="Git user.email")

    # devid use <key>
    p_use = sub.add_parser("use", help="Activate an identity (ssh-add + git config)")
    p_use.add_argument("key", nargs="?", help="SSH key name or path")

    # devid current
    sub.add_parser("current", help="Show current git identity and loaded SSH keys")

    args = parser.parse_args(argv)

    if args.command in ("list", "ls"):
        return cmd_list()
    elif args.command == "set":
        return cmd_set(args.key, args.name, args.email)
    elif args.command == "use":
        return cmd_use(args.key)
    elif args.command == "current":
        return cmd_current()
    else:
        # No subcommand → interactive selector
        return cmd_interactive()


def cmd_list() -> int:
    keys = discover_keys()
    config = load_config()

    if not keys:
        print("No SSH keys found in ~/.ssh/")
        return 1

    for key in keys:
        ident = config.find_by_key(str(key.path))
        label = f"  {key.name:<30}"
        if ident and ident.name:
            label += f"  {ident.name} <{ident.email}>"
        elif key.comment:
            label += f"  ({key.comment})"
        print(label)
    return 0


def cmd_set(key_ref: str, name: str, email: str) -> int:
    key_path = _resolve_key(key_ref)
    if not key_path:
        return 1

    config = load_config()
    config.set_identity(key_path, name, email)
    save_config(config)
    print(f"Saved: {key_ref} → {name} <{email}>")
    return 0


def cmd_use(key_ref: str | None) -> int:
    if key_ref is None:
        return cmd_interactive()

    key_path = _resolve_key(key_ref)
    if not key_path:
        return 1

    return _activate(key_path)


def cmd_current() -> int:
    name, email = get_git_identity()
    if name or email:
        print(f"git: {name} <{email}>")
    else:
        print("git: (not set)")

    from devid.ssh import ssh_agent_list
    loaded = ssh_agent_list()
    if loaded:
        print("ssh-agent:")
        for line in loaded:
            print(f"  {line}")
    else:
        print("ssh-agent: (empty)")
    return 0


def cmd_interactive() -> int:
    keys = discover_keys()
    config = load_config()

    if not keys:
        print("No SSH keys found in ~/.ssh/")
        return 1

    print("Available identities:\n")
    for i, key in enumerate(keys, 1):
        ident = config.find_by_key(str(key.path))
        if ident and ident.name:
            info = f"{ident.name} <{ident.email}>"
        elif key.comment:
            info = key.comment
        else:
            info = ""
        tag = f"  [{i}] {key.name}"
        if info:
            tag += f"  —  {info}"
        print(tag)

    print()
    try:
        choice = input("Select identity [1]: ").strip()
    except (EOFError, KeyboardInterrupt):
        print()
        return 1

    idx = int(choice) - 1 if choice else 0
    if idx < 0 or idx >= len(keys):
        print("Invalid selection.")
        return 1

    selected = keys[idx]
    key_path = str(selected.path)
    ident = config.find_by_key(key_path)

    # If no name/email cached, prompt for them
    if not ident or not ident.name:
        print(f"\nNo name/email saved for {selected.name}.")
        try:
            name = input("  Name: ").strip()
            email = input("  Email: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 1
        if name:
            config.set_identity(key_path, name, email)
            save_config(config)

    return _activate(key_path)


def _activate(key_path: str) -> int:
    from pathlib import Path

    config = load_config()
    ident = config.find_by_key(key_path)

    print(f"\n→ ssh-add {key_path}")
    if not ssh_add(Path(key_path)):
        return 1

    if ident and ident.name:
        print(f"→ git config --global user.name \"{ident.name}\"")
        print(f"→ git config --global user.email \"{ident.email}\"")
        if not set_git_identity(ident.name, ident.email):
            return 1
        print(f"\nActive: {ident.name} <{ident.email}>")
    else:
        print("\nSSH key loaded (no git identity configured for this key).")

    return 0


def _resolve_key(key_ref: str) -> str | None:
    """Resolve a key reference (name or path) to an absolute path."""
    from pathlib import Path

    path = Path(key_ref).expanduser()
    if path.is_file():
        return str(path.resolve())

    # Try as a name under ~/.ssh/
    ssh_path = Path.home() / ".ssh" / key_ref
    if ssh_path.is_file():
        return str(ssh_path.resolve())

    print(f"Key not found: {key_ref}")
    return None


if __name__ == "__main__":
    sys.exit(main())
