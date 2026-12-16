#!/usr/bin/env python3
"""Smoke test: boot the real FastAPI app with uvicorn, hit /health
and /extract (both prompt versions), check the monitoring log, shut
down. Exits non-zero on any failure.

Usage:
    python3 scripts/smoke_test.py [--port 8123]
Requires: fastapi + uvicorn installed (see requirements.txt).
"""
import argparse
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

NOTE = """Ops note SYN-N999 | 2026-11-15 08:00 | Patient SYN-P042
Department: Cardiology
Request: transfer_request
Priority: urgent
Beds needed: 2
Follow up in 3 days.
Summary: A bed on the receiving unit is needed so the transfer can proceed.
Note: An unrelated urgent case was discussed at handover earlier today."""


def _req(method, url, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(
        url, data=data, method=method,
        headers={"Content-Type": "application/json"},
    )
    with urllib.request.urlopen(req, timeout=10) as resp:
        return resp.status, json.loads(resp.read())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8123)
    args = ap.parse_args()

    env = dict(os.environ)
    env["MONITOR_LOG"] = os.path.join(ROOT, "outputs", "smoke-monitoring.jsonl")
    if os.path.exists(env["MONITOR_LOG"]):
        os.remove(env["MONITOR_LOG"])

    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app",
         "--host", "127.0.0.1", "--port", str(args.port)],
        cwd=ROOT, env=env,
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    base = f"http://127.0.0.1:{args.port}"
    try:
        deadline = time.time() + 20
        while True:
            try:
                status, body = _req("GET", f"{base}/health")
                break
            except Exception:
                if time.time() > deadline:
                    raise RuntimeError("server did not become healthy in 20s")
                time.sleep(0.5)
        assert status == 200 and body["status"] == "ok", body
        print(f"health OK: {body}")

        for version, expected in (
            # v2 reads the labelled lines: all fields correct.
            ("v2", {"department": "cardiology", "request_type": "transfer_request",
                    "priority": "urgent", "beds_needed": 2, "follow_up_days": 3}),
            # v1 scans loosely: it finds department / request / priority /
            # follow-up, but misses beds_needed — the label reads
            # "Beds needed: 2" (number AFTER "beds"), and v1 only looks
            # for a number BEFORE "bed(s)". Documented v1 limitation.
            ("v1", {"department": "cardiology", "request_type": "transfer_request",
                    "priority": "urgent", "beds_needed": None, "follow_up_days": 3}),
        ):
            status, body = _req("POST", f"{base}/extract", {
                "note_text": NOTE, "note_id": "SYN-N999",
                "prompt_version": version,
            })
            assert status == 200, body
            assert body["fields"] == expected, body
            print(f"extract {version} OK: latency_ms={body['latency_ms']} fields={body['fields']}")

        status, body = _req("GET", f"{base}/metrics")
        assert body["requests"] == 2, body
        print(f"metrics OK: {body}")

        logged = open(env["MONITOR_LOG"]).read().strip().split("\n")
        assert len(logged) == 2, logged
        print(f"monitoring log OK: {len(logged)} entries in outputs/smoke-monitoring.jsonl")
        print("SMOKE TEST PASSED")
    finally:
        proc.terminate()
        proc.wait(timeout=10)


if __name__ == "__main__":
    main()
