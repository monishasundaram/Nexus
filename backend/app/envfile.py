"""Minimal .env reader (no extra package). Real environment variables always win over the file."""
import os
from pathlib import Path


def parse_env(text: str) -> dict[str, str]:
    """KEY=value lines. Blank lines and lines starting with # are ignored; one pair of surrounding quotes is removed."""
    out: dict[str, str] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip()
        if not key.replace("_", "").isalnum() or key[0].isdigit():
            continue
        if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        out[key] = value
    return out


def load_env_file(path: Path) -> list[str]:
    """Sets variables from the file that are not already set. Returns the names it set."""
    if not path.is_file():
        return []
    set_now = []
    for key, value in parse_env(path.read_text(encoding="utf-8-sig")).items():
        if key not in os.environ:
            os.environ[key] = value
            set_now.append(key)
    return set_now
