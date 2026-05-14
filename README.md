# devid

SSH agent and git identity selector CLI. Discovers SSH keys in `~/.ssh/`, lets you pick one, loads it into `ssh-agent`, and sets `git config` user.name/email.

## Install

```bash
pip install -e .
```

## Usage

```bash
devid              # interactive selector
devid list         # show discovered keys and saved identities
devid set KEY NAME EMAIL  # associate name/email with a key
devid use KEY      # activate a specific identity
devid current      # show active git identity and ssh-agent keys
```

Config is stored in `~/.config/devid/config.json`.