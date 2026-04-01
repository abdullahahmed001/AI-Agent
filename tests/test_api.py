from __future__ import annotations

from dataclasses import dataclass

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from ai_agent import api
from ai_agent.database import Base, get_db


@dataclass
class FakeResult:
    final_output: str
    history: list[dict[str, str]]

    def to_input_list(self) -> list[dict[str, str]]:
        return self.history


@dataclass
class FakeWorkflow:
    plan: str
    research: str
    execution: str

    def render(self) -> str:
        return f"=== Planner ===\n{self.plan}\n\n=== Researcher ===\n{self.research}\n\n=== Executor ===\n{self.execution}"


@pytest.fixture
def client(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    test_engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(bind=test_engine, autoflush=False, autocommit=False, expire_on_commit=False)
    Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    monkeypatch.setattr(api, "run_agent", lambda message, history: FakeResult(
        final_output=f"echo:{message}",
        history=[*history, {"role": "user", "content": message}, {"role": "assistant", "content": f"echo:{message}"}],
    ))
    monkeypatch.setattr(api, "get_openai_api_key", lambda: "test-key")
    monkeypatch.setattr(api, "engine", test_engine)
    monkeypatch.setattr(api, "run_multi_agent_workflow", lambda goal, history: FakeWorkflow(
        plan=f"plan:{goal}",
        research=f"research:{goal}",
        execution=f"execution:{goal}",
    ))
    monkeypatch.setattr(api, "iter_multi_agent_workflow", lambda goal, history: iter([
        ("planner", f"plan:{goal}"),
        ("researcher", f"research:{goal}"),
        ("executor", f"execution:{goal}"),
    ]))

    api.app.dependency_overrides[get_db] = override_get_db
    with TestClient(api.app) as test_client:
        yield test_client
    api.app.dependency_overrides.clear()


def register(client: TestClient, username: str, password: str) -> str:
    response = client.post("/auth/register", json={"username": username, "password": password})
    assert response.status_code == 200
    return response.json()["access_token"]


def auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_register_login_and_me(client: TestClient):
    token = register(client, "alice", "supersecret123")

    me_response = client.get("/auth/me", headers=auth_headers(token))
    assert me_response.status_code == 200
    assert me_response.json()["username"] == "alice"

    login_response = client.post("/auth/login", json={"username": "alice", "password": "supersecret123"})
    assert login_response.status_code == 200
    assert login_response.json()["token_type"] == "bearer"


def test_sessions_are_isolated_per_user(client: TestClient):
    alice_token = register(client, "alice", "supersecret123")
    bob_token = register(client, "bob", "supersecret123")

    create_response = client.post("/sessions", json={"title": "Alice Session"}, headers=auth_headers(alice_token))
    assert create_response.status_code == 200
    session_id = create_response.json()["id"]

    alice_sessions = client.get("/sessions", headers=auth_headers(alice_token))
    bob_sessions = client.get("/sessions", headers=auth_headers(bob_token))

    assert len(alice_sessions.json()) == 1
    assert bob_sessions.json() == []

    forbidden = client.get(f"/sessions/{session_id}", headers=auth_headers(bob_token))
    assert forbidden.status_code == 404


def test_chat_and_workflow_persist_to_session(client: TestClient):
    token = register(client, "alice", "supersecret123")

    chat_response = client.post(
        "/chat",
        json={"message": "hello world", "history": []},
        headers=auth_headers(token),
    )
    assert chat_response.status_code == 200
    session_id = chat_response.json()["session_id"]
    assert chat_response.json()["output"] == "echo:hello world"

    workflow_response = client.post(
        "/workflow",
        json={"goal": "launch product", "history": [], "session_id": session_id},
        headers=auth_headers(token),
    )
    assert workflow_response.status_code == 200
    assert workflow_response.json()["plan"] == "plan:launch product"

    detail_response = client.get(f"/sessions/{session_id}", headers=auth_headers(token))
    assert detail_response.status_code == 200
    detail = detail_response.json()
    assert len(detail["history"]) == 2
    assert len(detail["workflow_runs"]) == 1
    assert detail["workflow_runs"][0]["goal"] == "launch product"
