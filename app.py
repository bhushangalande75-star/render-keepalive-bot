#!/usr/bin/env python3
"""
Render Keep-Alive Bot (Free Tier)
-----------------------------------
A tiny Flask web service, deployable on Render's FREE plan, that pings
your other Render app(s) on a background timer so they don't spin down.

IMPORTANT — this bot can itself go to sleep on Render's free tier if it
gets no inbound traffic. Its own internal ping loop is outbound traffic
and does NOT count towards keeping IT awake. So you need one more free
piece: an external uptime pinger (UptimeRobot, cron-job.org, etc.) that
hits THIS bot's own /health endpoint every ~10 minutes. See README.md
for setup. That's the only non-Render piece, and it's free too.

Env vars (set in Render dashboard):
  KEEPALIVE_URLS      Comma-separated URLs to ping (required)
  PING_INTERVAL_SECS  Seconds between ping cycles (default: 600 = 10 min)
  KEEPALIVE_TIMEOUT   Per-request timeout in seconds (default: 20)
"""

import os
import threading
import time
import urllib.request
import urllib.error
from datetime import datetime, timezone

from flask import Flask, jsonify

app = Flask(__name__)

PING_INTERVAL_SECS = int(os.environ.get("PING_INTERVAL_SECS", "600"))
REQUEST_TIMEOUT = int(os.environ.get("KEEPALIVE_TIMEOUT", "20"))

# Shared state so /status can report on the last cycle.
_state_lock = threading.Lock()
_state = {
    "last_run_utc": None,
    "results": {},   # url -> "ok" | "error: <msg>"
}


def get_targets() -> list[str]:
    raw = os.environ.get("KEEPALIVE_URLS", "").strip()
    return [u.strip() for u in raw.split(",") if u.strip()]


def ping_once(url: str) -> str:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "render-keepalive-bot/1.0"})
        with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as resp:
            return f"ok (HTTP {resp.status})"
    except urllib.error.HTTPError as e:
        # Server responded — target app is awake, even if it returned an error code.
        return f"ok (HTTP {e.code})"
    except Exception as e:
        return f"error: {e}"


def ping_loop():
    targets = get_targets()
    if not targets:
        print("WARNING: KEEPALIVE_URLS is empty — nothing to ping.", flush=True)
    while True:
        results = {}
        for url in get_targets():
            result = ping_once(url)
            results[url] = result
            print(f"[{datetime.now(timezone.utc).isoformat()}] {url} -> {result}", flush=True)
        with _state_lock:
            _state["last_run_utc"] = datetime.now(timezone.utc).isoformat()
            _state["results"] = results
        time.sleep(PING_INTERVAL_SECS)


@app.route("/")
def home():
    return jsonify({
        "service": "render-keepalive-bot",
        "targets": get_targets(),
        "ping_interval_secs": PING_INTERVAL_SECS,
    })


@app.route("/health")
def health():
    # This is the endpoint your external uptime pinger should hit,
    # so it keeps THIS bot itself awake.
    return jsonify({"status": "ok"})


@app.route("/status")
def status():
    with _state_lock:
        return jsonify(_state)


# Start the background ping thread once, when the module loads
# (works under `flask run` and under gunicorn).
_thread_started = False
_thread_lock = threading.Lock()


def start_background_thread_once():
    global _thread_started
    with _thread_lock:
        if not _thread_started:
            t = threading.Thread(target=ping_loop, daemon=True)
            t.start()
            _thread_started = True


start_background_thread_once()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port)
