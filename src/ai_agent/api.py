from __future__ import annotations

import json

import uvicorn
from fastapi import Depends, FastAPI, Header, HTTPException, Query, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from ai_agent.agent import iter_multi_agent_workflow, run_agent, run_multi_agent_workflow
from ai_agent.auth import create_token, decode_token
from ai_agent.config import get_model_name, get_openai_api_key
from ai_agent.database import Base, engine, get_db
from ai_agent.models import SessionRecord, User
from ai_agent.schemas import (
    AuthRequest,
    AuthResponse,
    ChatRequest,
    ChatResponse,
    Message,
    SessionCreateRequest,
    SessionDetail,
    SessionSummary,
    UserResponse,
    WorkflowRequest,
    WorkflowResponse,
    WorkflowRunRecord,
)
from ai_agent.storage import append_workflow_run, create_session, get_session, list_sessions, replace_chat_history
from ai_agent.users import authenticate_user, create_user, get_user


app = FastAPI(
    title="Python AI Agent API",
    version="0.2.0",
    description="FastAPI wrapper around a multi-agent workflow built with the OpenAI Agents SDK.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

bearer_scheme = HTTPBearer()


@app.on_event("startup")
def validate_environment() -> None:
    get_openai_api_key()
    Base.metadata.create_all(bind=engine)


def to_message_list(session: SessionRecord) -> list[Message]:
    return [Message(role=message.role, content=message.content) for message in session.messages]


def to_workflow_runs(session: SessionRecord) -> list[WorkflowRunRecord]:
    return [
        WorkflowRunRecord(
            id=run.id,
            goal=run.goal,
            created_at=run.created_at.isoformat(),
            plan=run.plan,
            research=run.research,
            execution=run.execution,
            rendered=run.rendered,
        )
        for run in session.workflow_runs
    ]


def to_session_summary(session: SessionRecord) -> SessionSummary:
    return SessionSummary(
        id=session.id,
        title=session.title,
        created_at=session.created_at.isoformat(),
        updated_at=session.updated_at.isoformat(),
        chat_message_count=len(session.messages),
        workflow_run_count=len(session.workflow_runs),
    )


def to_session_detail(session: SessionRecord) -> SessionDetail:
    return SessionDetail(
        id=session.id,
        title=session.title,
        created_at=session.created_at.isoformat(),
        updated_at=session.updated_at.isoformat(),
        history=to_message_list(session),
        workflow_runs=to_workflow_runs(session),
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    try:
        username = decode_token(credentials.credentials)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(exc),
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc

    user = get_user(db, username)
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User no longer exists",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return user


def get_user_from_token_string(db: Session, token: str) -> User:
    try:
        username = decode_token(token)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=str(exc)) from exc

    user = get_user(db, username)
    if user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User no longer exists")
    return user


def get_user_from_authorization_header(db: Session, authorization: str | None) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing bearer token")
    return get_user_from_token_string(db, authorization[len("Bearer "):].strip())


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "model": get_model_name()}


@app.post("/auth/register", response_model=AuthResponse, tags=["auth"])
def register(request: AuthRequest, db: Session = Depends(get_db)) -> AuthResponse:
    try:
        user = create_user(db, request.username, request.password)
    except ValueError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc

    return AuthResponse(access_token=create_token(user.username), username=user.username)


@app.post("/auth/login", response_model=AuthResponse, tags=["auth"])
def login(request: AuthRequest, db: Session = Depends(get_db)) -> AuthResponse:
    user = authenticate_user(db, request.username, request.password)
    if user is None:
        raise HTTPException(status_code=401, detail="Invalid username or password")

    return AuthResponse(access_token=create_token(user.username), username=user.username)


@app.get("/auth/me", response_model=UserResponse, tags=["auth"])
def me(current_user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse(username=current_user.username)


@app.get("/sessions", response_model=list[SessionSummary], tags=["sessions"])
def sessions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[SessionSummary]:
    return [to_session_summary(session) for session in list_sessions(db, current_user)]


@app.post("/sessions", response_model=SessionDetail, tags=["sessions"])
def create_session_route(
    request: SessionCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SessionDetail:
    session = create_session(db, current_user, request.title)
    return to_session_detail(session)


@app.get("/sessions/{session_id}", response_model=SessionDetail, tags=["sessions"])
def session_detail(
    session_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SessionDetail:
    session = get_session(db, current_user, session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return to_session_detail(session)


@app.post("/chat", response_model=ChatResponse, summary="Run a standard chat turn", tags=["agent"])
def chat(
    request: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChatResponse:
    session = get_session(db, current_user, request.session_id) if request.session_id else None
    if session is None:
        session = create_session(db, current_user, request.message[:80])

    history = [item.model_dump() for item in request.history] or [
        {"role": message.role, "content": message.content} for message in session.messages
    ]
    result = run_agent(request.message, history)
    updated_history = [
        Message(role=item["role"], content=item["content"])
        for item in result.to_input_list()
        if item.get("role") in {"user", "assistant"} and isinstance(item.get("content"), str)
    ]
    session = replace_chat_history(
        db,
        session,
        [item.model_dump() for item in updated_history],
        title_hint=request.message,
    )
    return ChatResponse(output=str(result.final_output), history=updated_history, session_id=session.id)


@app.post("/workflow", response_model=WorkflowResponse, summary="Run the planner, researcher, and executor workflow", tags=["workflow"])
def workflow(
    request: WorkflowRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> WorkflowResponse:
    session = get_session(db, current_user, request.session_id) if request.session_id else None
    if session is None:
        session = create_session(db, current_user, request.goal[:80])

    history = [item.model_dump() for item in request.history] or [
        {"role": message.role, "content": message.content} for message in session.messages
    ]
    result = run_multi_agent_workflow(request.goal, history)
    result_payload = {
        "plan": result.plan,
        "research": result.research,
        "execution": result.execution,
        "rendered": result.render(),
    }
    append_workflow_run(db, session, request.goal, result_payload, title_hint=request.goal)
    return WorkflowResponse(session_id=session.id, **result_payload)


@app.get("/workflow/stream", summary="Stream workflow stage outputs as server-sent events", tags=["workflow"])
def workflow_stream(
    goal: str = Query(..., min_length=1),
    session_id: str | None = Query(default=None),
    access_token: str | None = Query(default=None),
    db: Session = Depends(get_db),
    authorization: str | None = Header(default=None),
) -> StreamingResponse:
    current_user = (
        get_user_from_token_string(db, access_token)
        if access_token
        else get_user_from_authorization_header(db, authorization)
    )
    session = get_session(db, current_user, session_id) if session_id else None
    if session is None:
        session = create_session(db, current_user, goal[:80])

    history: list[dict[str, str]] = [
        {"role": message.role, "content": message.content} for message in session.messages
    ]

    def event_stream():
        stage_results: dict[str, str] = {}
        for stage, content in iter_multi_agent_workflow(goal, history):
            stage_results[stage] = content
            payload = json.dumps({"stage": stage, "content": content})
            yield f"event: stage\ndata: {payload}\n\n"

        result_payload = {
            "plan": stage_results.get("planner", ""),
            "research": stage_results.get("researcher", ""),
            "execution": stage_results.get("executor", ""),
            "rendered": (
                "=== Planner ===\n"
                f"{stage_results.get('planner', '')}\n\n"
                "=== Researcher ===\n"
                f"{stage_results.get('researcher', '')}\n\n"
                "=== Executor ===\n"
                f"{stage_results.get('executor', '')}"
            ),
        }
        append_workflow_run(db, session, goal, result_payload, title_hint=goal)
        yield f"event: session\ndata: {json.dumps({'session_id': session.id})}\n\n"
        yield "event: done\ndata: {\"status\":\"complete\"}\n\n"

    return StreamingResponse(event_stream(), media_type="text/event-stream")


def run() -> None:
    uvicorn.run("ai_agent.api:app", host="0.0.0.0", port=8000, reload=False)
