#!/usr/bin/env python3
"""
Render Keep-Alive Bot
----------------------
Pings one or more target URLs to prevent Render free-tier web services
from spinning down after 15 minutes of inactivity.

Intended deployment: Render "Cron Job" service (NOT a background worker
and NOT a second web service). A cron job spins up on schedule, runs
this script once, and exits — so it never itself becomes a service
that needs to be kept awake.

Recommended schedule: every 10 minutes -> */10 * * * *
(Render free-tier services sleep after ~15 min idle, so 10 min keeps
a comfortable margin.)

Config via environment variables (set these in the Render dashboard):
  KEEPALIVE_URLS   Comma-separated list of URLs to ping (required)
  KEEPALIVE_TIMEOUT  Request timeout in seconds (default: 20)
  KEEPALIVE_RETRIES  Retry attempts per URL on failure (default: 2)
"""

import os
import sys
import time
import urllib.request
import urllib.error

DEFAULT_TIMEOUT = 20
DEFAULT_RETRIES = 2


def get_targets() -> list[str]:
    raw = os.environ.get("KEEPALIVE_URLS", "").strip()
    if not raw:
        print("ERROR: KEEPALIVE_URLS env var is not set.", file=sys.stderr)
        print("Example: KEEPALIVE_URLS=https://your-app.onrender.com/health", file=sys.stderr)
        sys.exit(1)
    return [u.strip() for u in raw.split(",") if u.strip()]


def ping(url: str, timeout: int, retries: int) -> bool:
    last_error = None
    for attempt in range(1, retries + 2):  # first try + retries
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "render-keepalive-bot/1.0"})
            start = time.time()
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                elapsed = time.time() - start
                print(f"[OK] {url} -> HTTP {resp.status} in {elapsed:.2f}s (attempt {attempt})")
                return True
        except urllib.error.HTTPError as e:
            # Server responded (even with an error code) — app is awake.
            print(f"[OK-ish] {url} -> HTTP {e.code} (server responded, attempt {attempt})")
            return True
        except Exception as e:
            last_error = e
            print(f"[FAIL] {url} -> {e} (attempt {attempt})", file=sys.stderr)
            if attempt <= retries:
                time.sleep(3)
    print(f"[GIVE UP] {url} -> last error: {last_error}", file=sys.stderr)
    return False


def main() -> None:
    timeout = int(os.environ.get("KEEPALIVE_TIMEOUT", DEFAULT_TIMEOUT))
    retries = int(os.environ.get("KEEPALIVE_RETRIES", DEFAULT_RETRIES))
    targets = get_targets()

    print(f"Pinging {len(targets)} target(s)...")
    results = [ping(url, timeout, retries) for url in targets]

    if not all(results):
        # Non-zero exit marks the Render cron job run as "failed" so you
        # can see it in the Render dashboard / get notified.
        sys.exit(1)


if __name__ == "__main__":
    main()
