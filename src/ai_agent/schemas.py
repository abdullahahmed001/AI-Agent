from __future__ import annotations

from pydantic import BaseModel, Field


class Message(BaseModel):
    role: str = Field(..., examples=["user", "assistant"])
    content: str = Field(..., min_length=1)

    model_config = {
        "json_schema_extra": {
            "example": {
                "role": "user",
                "content": "Help me launch a developer tools startup."
            }
        }
    }


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, examples=["Help me outline a pricing strategy."])
    history: list[Message] = Field(default_factory=list)
    session_id: str | None = None

    model_config = {
        "json_schema_extra": {
            "example": {
                "message": "Help me outline a pricing strategy.",
                "session_id": "optional-session-id",
                "history": [
                    {"role": "user", "content": "We are building a B2B AI product."},
                    {"role": "assistant", "content": "Who is the buyer and what problem do you solve?"}
                ]
            }
        }
    }


class ChatResponse(BaseModel):
    output: str
    history: list[Message]
    session_id: str

    model_config = {
        "json_schema_extra": {
            "example": {
                "session_id": "optional-session-id",
                "output": "Start with a simple three-tier pricing model tied to usage and team size.",
                "history": [
                    {"role": "user", "content": "Help me outline a pricing strategy."},
                    {"role": "assistant", "content": "Start with a simple three-tier pricing model tied to usage and team size."}
                ]
            }
        }
    }


class WorkflowRequest(BaseModel):
    goal: str = Field(..., min_length=1, examples=["Create a launch plan for a new B2B AI analytics product."])
    history: list[Message] = Field(default_factory=list)
    session_id: str | None = None

    model_config = {
        "json_schema_extra": {
            "example": {
                "goal": "Create a launch plan for a new B2B AI analytics product.",
                "session_id": "optional-session-id",
                "history": []
            }
        }
    }


class WorkflowResponse(BaseModel):
    session_id: str
    plan: str
    research: str
    execution: str
    rendered: str

    model_config = {
        "json_schema_extra": {
            "example": {
                "session_id": "optional-session-id",
                "plan": "Goal: Launch the product.\nPlan: Define ICP, pricing, funnel, and sales motion.\nRisks: Weak positioning and long feedback loops.",
                "research": "Findings: Mid-market buyers care about ROI.\nGaps: No pricing validation.\nRecommendations: Run 10 interviews and 3 landing page tests.",
                "execution": "Immediate Actions: Draft messaging and recruit design partners.\nDeliverables: ICP brief, pricing draft, launch timeline.\nNext Prompt: Turn this into a 30-day execution schedule.",
                "rendered": "=== Planner ===\n...\n\n=== Researcher ===\n...\n\n=== Executor ===\n..."
            }
        }
    }


class SessionCreateRequest(BaseModel):
    title: str | None = None


class AuthRequest(BaseModel):
    username: str = Field(..., min_length=3)
    password: str = Field(..., min_length=8)


class AuthResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    username: str


class UserResponse(BaseModel):
    username: str


class WorkflowRunRecord(BaseModel):
    id: str
    goal: str
    created_at: str
    plan: str
    research: str
    execution: str
    rendered: str


class SessionSummary(BaseModel):
    id: str
    title: str
    created_at: str
    updated_at: str
    chat_message_count: int
    workflow_run_count: int


class SessionDetail(BaseModel):
    id: str
    title: str
    created_at: str
    updated_at: str
    history: list[Message]
    workflow_runs: list[WorkflowRunRecord]
