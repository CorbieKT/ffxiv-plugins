#!/usr/bin/env python3
"""Keep the scheduled feed sync from being disabled by GitHub inactivity.

GitHub disables scheduled workflows in public repositories after 60 days
without repository activity. Refresh a tiny timestamp file when the last
heartbeat is at least 20 days old; this keeps the sync workflow active.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path


ROOT = Path(__file__).resolve().parent.parent
HEARTBEAT = ROOT / ".github" / "last-sync.txt"
MAX_AGE = timedelta(days=20)


def parse_timestamp(value: str) -> datetime | None:
    try:
        parsed = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    if parsed.tzinfo is None:
        return None
    return parsed.astimezone(timezone.utc)


def main() -> int:
    now = datetime.now(timezone.utc)
    try:
        previous = parse_timestamp(HEARTBEAT.read_text(encoding="utf-8"))
    except OSError:
        previous = None
    if previous is not None and now - previous < MAX_AGE:
        print(f"Sync heartbeat is recent ({previous.isoformat()}); no update needed.")
        return 0

    HEARTBEAT.parent.mkdir(parents=True, exist_ok=True)
    HEARTBEAT.write_text(
        now.strftime("%Y-%m-%dT%H:%M:%SZ") + "\n", encoding="utf-8", newline="\n"
    )
    print(f"Updated sync heartbeat to {now.strftime('%Y-%m-%dT%H:%M:%SZ')}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
