"""OAuth Launch Guides backend package."""

import os
import pathlib
import re


def _load_local_env():
    """Load simple KEY=value entries from the repo's ignored .env for local runs.

    Existing process variables win, so Vercel and shell-provided secrets are never
    replaced by a local file. This intentionally supports only the small dotenv
    subset the project needs; values are not interpolated or executed.
    """
    env_file = pathlib.Path(__file__).resolve().parent.parent / ".env"
    try:
        lines = env_file.read_text(encoding="utf-8").splitlines()
    except FileNotFoundError:
        return

    for line in lines:
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if key.startswith("export "):
            key = key[7:].strip()
        if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", key):
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        os.environ.setdefault(key, value)


_load_local_env()

