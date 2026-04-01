from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from ai_agent.models import ChatMessage, SessionRecord, User, WorkflowRun


def _now() -> datetime:
    return datetime.now(timezone.utc)


def list_sessions(db: Session, user: User) -> list[SessionRecord]:
    return list(
        db.scalars(
            select(SessionRecord)
            .where(SessionRecord.owner_id == user.id)
            .order_by(SessionRecord.updated_at.desc())
        )
    )


def create_session(db: Session, user: User, title: str | None = None) -> SessionRecord:
    session = SessionRecord(owner_id=user.id, title=(title or "New Session").strip() or "New Session")
    db.add(session)
    db.commit()
    db.refresh(session)
    return session


def get_session(db: Session, user: User, session_id: str) -> SessionRecord | None:
    return db.scalar(
        select(SessionRecord).where(SessionRecord.id == session_id, SessionRecord.owner_id == user.id)
    )


def replace_chat_history(db: Session, session: SessionRecord, history: list[dict], title_hint: str | None = None) -> SessionRecord:
    for existing in list(session.messages):
        db.delete(existing)

    for item in history:
        db.add(ChatMessage(session_id=session.id, role=item["role"], content=item["content"]))

    session.updated_at = _now()
    if title_hint and session.title == "New Session":
        session.title = title_hint[:80]
    db.commit()
    db.refresh(session)
    return session


def append_workflow_run(
    db: Session,
    session: SessionRecord,
    goal: str,
    result: dict,
    title_hint: str | None = None,
) -> SessionRecord:
    run = WorkflowRun(
        session_id=session.id,
        goal=goal,
        plan=result["plan"],
        research=result["research"],
        execution=result["execution"],
        rendered=result["rendered"],
    )
    db.add(run)
    session.updated_at = _now()
    if title_hint and session.title == "New Session":
        session.title = title_hint[:80]
    db.commit()
    db.refresh(session)
    return session
