from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path

from agents import function_tool

from ai_agent.config import DATA_DIR, NOTES_FILE


def _ensure_data_store() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not NOTES_FILE.exists():
        NOTES_FILE.write_text("[]", encoding="utf-8")


def _load_notes() -> list[dict[str, str]]:
    _ensure_data_store()
    raw = NOTES_FILE.read_text(encoding="utf-8")
    return json.loads(raw)


def _save_notes(notes: list[dict[str, str]]) -> None:
    _ensure_data_store()
    NOTES_FILE.write_text(json.dumps(notes, indent=2), encoding="utf-8")


@function_tool
def get_current_utc_time() -> str:
    """Return the current UTC timestamp in ISO-8601 format."""
    return datetime.now(timezone.utc).isoformat()


@function_tool
def calculate(expression: str) -> str:
    """Evaluate a simple arithmetic expression using numbers and operators."""
    allowed_chars = set("0123456789+-*/(). ")
    if any(char not in allowed_chars for char in expression):
        return "Only digits, spaces, parentheses, and + - * / are allowed."

    try:
        result = eval(expression, {"__builtins__": {}}, {})
    except Exception as exc:
        return f"Could not evaluate expression: {exc}"
    return f"{expression.strip()} = {result}"


@function_tool
def save_note(title: str, body: str) -> str:
    """Save a note to the local notes store."""
    notes = _load_notes()
    notes.append({"title": title.strip(), "body": body.strip()})
    _save_notes(notes)
    return f"Saved note '{title.strip()}'"


@function_tool
def list_notes() -> str:
    """List all saved note titles."""
    notes = _load_notes()
    if not notes:
        return "No notes saved yet."
    return "\n".join(f"- {note['title']}" for note in notes)


@function_tool
def search_notes(query: str) -> str:
    """Search saved notes by keyword."""
    notes = _load_notes()
    needle = query.lower().strip()
    matches = [
        note for note in notes
        if needle in note["title"].lower() or needle in note["body"].lower()
    ]
    if not matches:
        return f"No notes matched '{query}'."
    return "\n\n".join(
        f"Title: {note['title']}\nBody: {note['body']}" for note in matches[:5]
    )

