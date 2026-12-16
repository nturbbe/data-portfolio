"""FastAPI microservice: Clinical Operations LLM Assistant (synthetic).

Endpoints
---------
GET  /health    -> {"status": "ok", "model": "rule-based-stand-in-v1"}
POST /extract   -> extract structured fields from one ops note.
GET  /metrics   -> counts read back from the JSONL monitoring log.

Every /extract call is appended to the monitoring log
(``outputs/monitoring.jsonl`` by default, or ``$MONITOR_LOG``):
one JSON object per request with prompt_version, latency_ms,
fields extracted, and which fields were abstained on. No note text
is logged beyond its synthetic note_id when supplied — the log is
for latency / abstention monitoring, not a data store.

Run:
    pip install -r requirements.txt
    uvicorn app.main:app --host 0.0.0.0 --port 8000
"""
from __future__ import annotations

import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from app.extractor import FIELDS, build_prompt
from app.llm_client import MODEL_NAME, RuleBasedStandInClient

ROOT = Path(__file__).resolve().parents[1]
MONITOR_LOG = Path(os.environ.get("MONITOR_LOG", ROOT / "outputs" / "monitoring.jsonl"))

app = FastAPI(
    title="Clinical Operations LLM Assistant (synthetic)",
    description=(
        "Extracts structured fields from synthetic clinical-operations "
        "notes. The extractor is a deterministic rule-based STAND-IN for "
        "an LLM (no model is called, no API key needed); see "
        "app/llm_client.py for the pluggable client interface."
    ),
    version="0.1.0",
)

_clients = {v: RuleBasedStandInClient(prompt_version=v) for v in ("v1", "v2")}


class ExtractRequest(BaseModel):
    note_text: str = Field(..., min_length=1)
    note_id: str | None = None
    prompt_version: str = "v2"


class ExtractResponse(BaseModel):
    note_id: str | None
    fields: dict
    abstained: list[str]
    prompt_version: str
    model: str
    latency_ms: float


def _log(entry: dict) -> None:
    MONITOR_LOG.parent.mkdir(parents=True, exist_ok=True)
    with MONITOR_LOG.open("a") as f:
        f.write(json.dumps(entry) + "\n")


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "model": MODEL_NAME}


@app.post("/extract", response_model=ExtractResponse)
def extract(req: ExtractRequest) -> ExtractResponse:
    if req.prompt_version not in ("v1", "v2"):
        raise HTTPException(status_code=422, detail="prompt_version must be 'v1' or 'v2'")
    started = time.perf_counter()
    # Build the prompt (v1 or v2) and run it through the matching
    # stand-in client, so the API path exercises exactly what the
    # eval harness measures.
    prompt = build_prompt(req.note_text, req.prompt_version)
    raw = _clients[req.prompt_version].complete(prompt)
    parsed = json.loads(raw)
    result = {"fields": parsed, "abstained": [f for f in FIELDS if parsed[f] is None]}
    latency_ms = (time.perf_counter() - started) * 1000
    _log(
        {
            "ts": datetime.now(timezone.utc).isoformat(),
            "note_id": req.note_id,
            "prompt_version": req.prompt_version,
            "model": MODEL_NAME,
            "latency_ms": round(latency_ms, 3),
            "fields_extracted": [f for f in FIELDS if result["fields"][f] is not None],
            "abstained": result["abstained"],
        }
    )
    return ExtractResponse(
        note_id=req.note_id,
        fields=result["fields"],
        abstained=result["abstained"],
        prompt_version=req.prompt_version,
        model=MODEL_NAME,
        latency_ms=round(latency_ms, 3),
    )


@app.get("/metrics")
def metrics() -> dict:
    if not MONITOR_LOG.exists():
        return {"requests": 0, "mean_latency_ms": None, "by_prompt_version": {}}
    rows = [json.loads(line) for line in MONITOR_LOG.read_text().splitlines() if line.strip()]
    by_version: dict[str, int] = {}
    for r in rows:
        by_version[r["prompt_version"]] = by_version.get(r["prompt_version"], 0) + 1
    mean_lat = sum(r["latency_ms"] for r in rows) / len(rows) if rows else None
    return {
        "requests": len(rows),
        "mean_latency_ms": round(mean_lat, 3) if mean_lat is not None else None,
        "by_prompt_version": by_version,
    }
