"""LangGraph tools for the HCP CRM sales co-pilot agent."""
import json
import os
import re
from datetime import date as date_cls, datetime
from typing import Optional, Union

from langchain_core.tools import tool
from langchain_groq import ChatGroq

from ..db import SessionLocal
from ..models import HCP, Interaction
from .prompts import EXTRACTION_PROMPT


GROQ_MODEL = os.getenv("GROQ_MODEL", "gemma2-9b-it")


def _llm(temperature: float = 0.0) -> ChatGroq:
    return ChatGroq(model=GROQ_MODEL, temperature=temperature)


def _parse_json(raw: str) -> dict:
    """Robustly extract a JSON object from the LLM response."""
    raw = raw.strip()
    if raw.startswith("```"):
        raw = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw, flags=re.MULTILINE)
    match = re.search(r"\{.*\}", raw, re.DOTALL)
    if not match:
        return {}
    try:
        return json.loads(match.group(0))
    except json.JSONDecodeError:
        return {}


def _resolve_hcp(db, hcp_name: str) -> HCP:
    """Find existing HCP by fuzzy name match, or create a new one.

    Strategy: substring match → token-overlap match → create new.
    Token match handles cases like "Dr. Sharma" matching "Dr. Anjali Sharma"
    by checking if every non-stopword token in the query appears in the candidate.
    """
    if not hcp_name:
        hcp_name = "Unknown HCP"

    rows = db.query(HCP).all()
    q_lower = hcp_name.lower()

    for h in rows:
        n_lower = h.name.lower()
        if q_lower in n_lower or n_lower in q_lower:
            return h

    stop = {"dr", "dr.", "doctor", "mr", "mr.", "ms", "ms.", "mrs", "mrs."}
    q_tokens = {t.strip(".,") for t in q_lower.split()} - stop
    if q_tokens:
        for h in rows:
            n_tokens = {t.strip(".,") for t in h.name.lower().split()} - stop
            if q_tokens.issubset(n_tokens):
                return h

    new = HCP(name=hcp_name, specialty="", organization="")
    db.add(new)
    db.commit()
    db.refresh(new)
    return new


# =====================================================================
# Tool 1 — log_interaction (MANDATORY)
# =====================================================================
@tool
def log_interaction(raw_text: str) -> dict:
    """Persist a new HCP interaction from the rep's free-text note.

    Uses the LLM to extract structured fields (HCP name, type, date, topics,
    sentiment, outcomes, follow-ups, materials, samples), inserts an Interaction
    row, and returns the structured payload so the UI can prefill the form.

    Args:
        raw_text: The rep's natural-language description of the interaction.
    """
    today = date_cls.today().isoformat()
    prompt = EXTRACTION_PROMPT.format(today=today, note=raw_text)
    response = _llm().invoke(prompt)
    data = _parse_json(response.content)

    db = SessionLocal()
    try:
        hcp = _resolve_hcp(db, data.get("hcp_name", ""))

        parsed_date = None
        if data.get("date"):
            try:
                parsed_date = datetime.strptime(data["date"], "%Y-%m-%d").date()
            except ValueError:
                parsed_date = None

        row = Interaction(
            hcp_id=hcp.id,
            type=data.get("type") or "Meeting",
            date=parsed_date or date_cls.today(),
            topics=data.get("topics", "") or "",
            sentiment=data.get("sentiment") or "Neutral",
            outcomes=data.get("outcomes", "") or "",
            follow_ups=data.get("follow_ups", "") or "",
            materials=data.get("materials", "") or "",
            samples=data.get("samples", "") or "",
        )
        db.add(row)
        db.commit()
        db.refresh(row)

        return {
            "ok": True,
            "interaction_id": row.id,
            "hcp": {"id": hcp.id, "name": hcp.name},
            "extracted": {
                "hcp_id": hcp.id,
                "hcp_name": hcp.name,
                "type": row.type,
                "date": row.date.isoformat() if row.date else None,
                "topics": row.topics,
                "sentiment": row.sentiment,
                "outcomes": row.outcomes,
                "follow_ups": row.follow_ups,
                "materials": row.materials,
                "samples": row.samples,
            },
        }
    finally:
        db.close()


# =====================================================================
# Tool 2 — edit_interaction (MANDATORY)
# =====================================================================
@tool
def edit_interaction(
    interaction_id: Union[int, str],
    sentiment: Optional[str] = None,
    topics: Optional[str] = None,
    outcomes: Optional[str] = None,
    follow_ups: Optional[str] = None,
    type: Optional[str] = None,
) -> dict:
    """Update fields on an existing interaction by id.

    Pass only the fields that should change. Returns the updated record.
    """
    try:
        interaction_id = int(interaction_id)
    except (TypeError, ValueError):
        return {"ok": False, "error": f"Invalid interaction_id: {interaction_id}"}

    db = SessionLocal()
    try:
        row = db.query(Interaction).get(interaction_id)
        if not row:
            return {"ok": False, "error": f"Interaction {interaction_id} not found"}
        updates = {
            "sentiment": sentiment,
            "topics": topics,
            "outcomes": outcomes,
            "follow_ups": follow_ups,
            "type": type,
        }
        for k, v in updates.items():
            if v is not None:
                setattr(row, k, v)
        db.commit()
        db.refresh(row)
        hcp = db.query(HCP).get(row.hcp_id)
        return {
            "ok": True,
            "interaction_id": row.id,
            "updated": {k: v for k, v in updates.items() if v is not None},
            "extracted": {
                "hcp_id": row.hcp_id,
                "hcp_name": hcp.name if hcp else "",
                "type": row.type,
                "date": row.date.isoformat() if row.date else None,
                "topics": row.topics,
                "sentiment": row.sentiment,
                "outcomes": row.outcomes,
                "follow_ups": row.follow_ups,
                "materials": row.materials,
                "samples": row.samples,
            },
        }
    finally:
        db.close()


# =====================================================================
# Tool 3 — search_hcp
# =====================================================================
@tool
def search_hcp(query: str) -> dict:
    """Find HCPs whose name contains the query string (case-insensitive)."""
    db = SessionLocal()
    try:
        like = f"%{query}%"
        rows = db.query(HCP).filter(HCP.name.ilike(like)).limit(10).all()
        return {
            "matches": [
                {"id": h.id, "name": h.name, "specialty": h.specialty, "organization": h.organization}
                for h in rows
            ]
        }
    finally:
        db.close()


# =====================================================================
# Tool 4 — suggest_follow_ups
# =====================================================================
@tool
def suggest_follow_ups(
    interaction_id: Optional[Union[int, str]] = None,
    topics: Optional[str] = None,
) -> dict:
    """Generate 3 concrete next-step actions for the rep.

    Provide either an interaction_id (looks up topics from DB) or a topics string.
    """
    if interaction_id is not None:
        try:
            interaction_id = int(interaction_id)
        except (TypeError, ValueError):
            interaction_id = None

    if interaction_id and not topics:
        db = SessionLocal()
        try:
            row = db.query(Interaction).get(interaction_id)
            if row:
                topics = f"{row.topics}. Outcomes: {row.outcomes}"
        finally:
            db.close()

    if not topics:
        return {"suggestions": []}

    prompt = (
        "You are a pharma sales coach. Given these meeting topics, propose exactly 3 "
        "short, concrete next-step actions for the rep. Output one suggestion per line, "
        "no numbering, no preamble.\n\nTopics: " + topics
    )
    response = _llm(temperature=0.4).invoke(prompt)
    lines = [ln.strip(" -•*") for ln in response.content.splitlines() if ln.strip()]
    return {"suggestions": lines[:3]}


# =====================================================================
# Tool 5 — get_hcp_history
# =====================================================================
@tool
def get_hcp_history(hcp_name: str, limit: int = 5) -> dict:
    """Return the most recent interactions for an HCP matched by name."""
    db = SessionLocal()
    try:
        hcp = (
            db.query(HCP)
            .filter(HCP.name.ilike(f"%{hcp_name}%"))
            .first()
        )
        if not hcp:
            return {"ok": False, "error": f"No HCP matching '{hcp_name}'"}
        rows = (
            db.query(Interaction)
            .filter(Interaction.hcp_id == hcp.id)
            .order_by(Interaction.created_at.desc())
            .limit(limit)
            .all()
        )
        return {
            "ok": True,
            "hcp": {"id": hcp.id, "name": hcp.name},
            "interactions": [
                {
                    "id": r.id,
                    "type": r.type,
                    "date": r.date.isoformat() if r.date else None,
                    "topics": r.topics,
                    "sentiment": r.sentiment,
                    "outcomes": r.outcomes,
                }
                for r in rows
            ],
        }
    finally:
        db.close()


ALL_TOOLS = [
    log_interaction,
    edit_interaction,
    search_hcp,
    suggest_follow_ups,
    get_hcp_history,
]
