"""Rule-based extraction policies for synthetic clinical-ops notes.

STAND-IN, NOT AN LLM. Two prompt versions, two policies:

* ``v1`` — loose keyword scan of the whole note. It is fooled by
  distractor sentences ("an urgent case was discussed earlier..."),
  negations ("not urgent"), and numbers that refer to something else
  ("3 beds were freed yesterday"). This is a *known limitation*,
  kept deliberately so the eval harness can show what prompt
  discipline fixes.
* ``v2`` — structured prompt: read only the labelled lines
  (``Department:`` / ``Request:`` / ``Priority:`` / ``Beds needed:`` /
  ``Follow up in N days.``). A field with no labelled line is
  returned as ``None`` (abstain) instead of guessed.

Both return the same shape::

    {"fields": {"department": ..., "request_type": ...,
                "priority": ..., "beds_needed": ...,
                "follow_up_days": ...},
     "abstained": ["follow_up_days", ...]}

Field vocabularies are fixed; anything outside them is ``None``.
"""
from __future__ import annotations

import re

DEPARTMENTS = {
    "surgery",
    "emergency",
    "oncology",
    "cardiology",
    "orthopedics",
    "pediatrics",
}
REQUEST_TYPES = {
    "bed_request",
    "discharge_planning",
    "equipment_request",
    "staffing_request",
    "transfer_request",
}
PRIORITIES = {"routine", "urgent", "emergent"}
FIELDS = ["department", "request_type", "priority", "beds_needed", "follow_up_days"]

PROMPT_V1 = """Extract the following fields from the clinical operations note
and return them as JSON: department, request_type, priority,
beds_needed, follow_up_days.
NOTE:
{note}"""

PROMPT_V2 = """You extract structured fields from a clinical operations note.
Read ONLY the labelled lines (Department:, Request:, Priority:,
Beds needed:, Follow up in N days.). Ignore narrative sentences:
they may mention other cases, past events, or unrelated numbers.
- department: one of surgery, emergency, oncology, cardiology,
  orthopedics, pediatrics.
- request_type: one of bed_request, discharge_planning,
  equipment_request, staffing_request, transfer_request.
- priority: one of routine, urgent, emergent.
- beds_needed: integer 0-6, or null when the note does not state it
  (beds are only relevant to bed_request / transfer_request).
- follow_up_days: integer, or null when the note does not state it.
If a field is not stated on a labelled line, return null for it.
Do NOT guess. Return JSON only.
NOTE:
{note}"""

PROMPTS = {"v1": PROMPT_V1, "v2": PROMPT_V2}


def build_prompt(note_text: str, prompt_version: str = "v2") -> str:
    if prompt_version not in PROMPTS:
        raise ValueError(f"unknown prompt_version {prompt_version!r}; use 'v1' or 'v2'")
    return PROMPTS[prompt_version].format(note=note_text)


def _labelled(note_text: str, label: str) -> str | None:
    m = re.search(rf"^{label}:\s*(.+?)\s*$", note_text, re.MULTILINE | re.IGNORECASE)
    return m.group(1).strip() if m else None


def _extract_v1(note_text: str) -> dict:
    text = note_text.lower()
    fields: dict = {f: None for f in FIELDS}
    for dept in DEPARTMENTS:
        if dept in text:
            fields["department"] = dept
            break
    for req in REQUEST_TYPES:
        if req.replace("_", " ") in text or req in text:
            fields["request_type"] = req
            break
    # Loose scan: first priority word anywhere wins — fooled by
    # distractors ("an urgent case was discussed earlier") and by
    # negations ("not urgent" still contains "urgent").
    for pri in ("emergent", "urgent", "routine"):
        if pri in text:
            fields["priority"] = pri
            break
    # First number before "bed(s)" anywhere — fooled by distractors
    # such as "3 beds were freed yesterday".
    m = re.search(r"(\d+)\s+beds?\b", text)
    if m:
        fields["beds_needed"] = int(m.group(1))
    # First number before "day(s)" anywhere — fooled by "reviewed
    # 5 days ago".
    m = re.search(r"(\d+)\s+days?\b", text)
    if m:
        fields["follow_up_days"] = int(m.group(1))
    return fields


def _extract_v2(note_text: str) -> dict:
    fields: dict = {f: None for f in FIELDS}
    dept = _labelled(note_text, "Department")
    if dept and dept.lower() in DEPARTMENTS:
        fields["department"] = dept.lower()
    req = _labelled(note_text, "Request")
    if req and req.lower() in REQUEST_TYPES:
        fields["request_type"] = req.lower()
    pri = _labelled(note_text, "Priority")
    if pri and pri.lower() in PRIORITIES:
        fields["priority"] = pri.lower()
    beds = _labelled(note_text, "Beds needed")
    if beds is not None:
        try:
            value = int(beds)
            if 0 <= value <= 6:
                fields["beds_needed"] = value
        except ValueError:
            pass  # non-numeric label -> abstain, do not guess
    m = re.search(r"Follow up in (\d+) days?\.", note_text, re.IGNORECASE)
    if m:
        fields["follow_up_days"] = int(m.group(1))
    return fields


def extract_fields(note_text: str, prompt_version: str = "v2") -> dict:
    if prompt_version == "v1":
        fields = _extract_v1(note_text)
    elif prompt_version == "v2":
        fields = _extract_v2(note_text)
    else:
        raise ValueError(f"unknown prompt_version {prompt_version!r}; use 'v1' or 'v2'")
    abstained = [f for f in FIELDS if fields[f] is None]
    return {"fields": fields, "abstained": abstained}
