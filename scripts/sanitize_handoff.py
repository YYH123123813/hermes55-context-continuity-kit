#!/usr/bin/env python3
"""Remove obviously sensitive lines from a live handoff before sharing.

This is intentionally conservative. Review the output manually before publishing.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

SENSITIVE = re.compile(
    r"(?i)(api[_-]?key|secret|token|password|bearer|cookie|auth_token|ct0|session|\.env|auth\.json|GITHUB_TOKEN|X_ACCESS_TOKEN|sk-[A-Za-z0-9])"
)


def sanitize(text: str) -> str:
    lines = []
    for line in text.splitlines():
        if SENSITIVE.search(line):
            lines.append("[REDACTED sensitive line]")
        else:
            lines.append(line)
    return "\n".join(lines).strip() + "\n"


def main() -> int:
    if len(sys.argv) not in {2, 3}:
        print("usage: sanitize_handoff.py input.md [output.md]", file=sys.stderr)
        return 2
    src = Path(sys.argv[1]).expanduser()
    out = Path(sys.argv[2]).expanduser() if len(sys.argv) == 3 else None
    clean = sanitize(src.read_text(encoding="utf-8", errors="replace"))
    if out:
        out.write_text(clean, encoding="utf-8")
    else:
        print(clean, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
