from __future__ import annotations

from dataclasses import dataclass
from typing import Iterator

from agents import Agent, Runner

from ai_agent.config import get_model_name
from ai_agent.tools import (
    calculate,
    get_current_utc_time,
    list_notes,
    save_note,
    search_notes,
)


MODEL = get_model_name()


@dataclass
class WorkflowResult:
    plan: str
    research: str
    execution: str

    def render(self) -> str:
        return (
            "=== Planner ===\n"
            f"{self.plan}\n\n"
            "=== Researcher ===\n"
            f"{self.research}\n\n"
            "=== Executor ===\n"
            f"{self.execution}"
        )


research_agent = Agent(
    name="Research Agent",
    model=MODEL,
    handoff_description="Use for research-heavy questions, comparisons, and synthesis.",
    instructions=(
        "You are a research specialist. Gather the relevant facts from available context, "
        "structure findings clearly, and highlight uncertainty when needed."
    ),
    tools=[get_current_utc_time, list_notes, search_notes],
)


planner_agent = Agent(
    name="Planner Agent",
    model=MODEL,
    handoff_description="Use for creating plans, breaking work into steps, and prioritizing next actions.",
    instructions=(
        "You are a planning specialist. Break goals into concrete steps, identify risks, "
        "dependencies, and assumptions, and produce an execution-ready plan. "
        "Output three sections exactly: Goal, Plan, Risks."
    ),
    tools=[calculate, get_current_utc_time, list_notes, save_note, search_notes],
)


execution_agent = Agent(
    name="Execution Agent",
    model=MODEL,
    handoff_description="Use for turning validated plans into concrete actions, drafts, and next steps.",
    instructions=(
        "You are an execution specialist. Given a goal, plan, and research findings, produce a concrete "
        "execution package. Output three sections exactly: Immediate Actions, Deliverables, Next Prompt."
    ),
    tools=[calculate, get_current_utc_time, list_notes, save_note, search_notes],
)


memory_agent = Agent(
    name="Memory Agent",
    model=MODEL,
    handoff_description="Use for saving, retrieving, and organizing user notes and decisions.",
    instructions=(
        "You manage local notes. Prefer using the note tools when the user wants to save, "
        "retrieve, or summarize remembered information."
    ),
    tools=[list_notes, save_note, search_notes],
)


triage_agent = Agent(
    name="Triage Agent",
    model=MODEL,
    instructions=(
        "You are a practical general-purpose AI agent. Decide whether to answer directly or hand "
        "off to the research, planning, execution, or memory specialist. Use tools when they improve accuracy. "
        "Keep answers concise, concrete, and useful."
    ),
    tools=[calculate, get_current_utc_time, list_notes, save_note, search_notes],
    handoffs=[research_agent, planner_agent, execution_agent, memory_agent],
)


def run_agent(user_input: str, history: list[dict[str, str]] | None = None):
    input_items = list(history or [])
    input_items.append({"role": "user", "content": user_input})
    return Runner.run_sync(triage_agent, input_items)


def run_multi_agent_workflow(user_input: str, history: list[dict[str, str]] | None = None) -> WorkflowResult:
    shared_history = list(history or [])

    planner_prompt = (
        "Create an execution plan for the user's request.\n\n"
        f"User request:\n{user_input}"
    )
    planner_input = shared_history + [{"role": "user", "content": planner_prompt}]
    planner_result = Runner.run_sync(planner_agent, planner_input)
    plan = str(planner_result.final_output)

    researcher_prompt = (
        "Review the user's request and the planner's output. Validate assumptions, identify missing context, "
        "and strengthen the plan with relevant facts or cautions.\n\n"
        f"User request:\n{user_input}\n\n"
        f"Planner output:\n{plan}\n\n"
        "Output three sections exactly: Findings, Gaps, Recommendations."
    )
    researcher_input = shared_history + [{"role": "user", "content": researcher_prompt}]
    researcher_result = Runner.run_sync(research_agent, researcher_input)
    research = str(researcher_result.final_output)

    execution_prompt = (
        "Use the planner and researcher outputs to create a practical execution package.\n\n"
        f"User request:\n{user_input}\n\n"
        f"Planner output:\n{plan}\n\n"
        f"Research output:\n{research}"
    )
    execution_input = shared_history + [{"role": "user", "content": execution_prompt}]
    execution_result = Runner.run_sync(execution_agent, execution_input)
    execution = str(execution_result.final_output)

    return WorkflowResult(plan=plan, research=research, execution=execution)


def iter_multi_agent_workflow(user_input: str, history: list[dict[str, str]] | None = None) -> Iterator[tuple[str, str]]:
    shared_history = list(history or [])

    planner_prompt = (
        "Create an execution plan for the user's request.\n\n"
        f"User request:\n{user_input}"
    )
    planner_input = shared_history + [{"role": "user", "content": planner_prompt}]
    planner_result = Runner.run_sync(planner_agent, planner_input)
    plan = str(planner_result.final_output)
    yield "planner", plan

    researcher_prompt = (
        "Review the user's request and the planner's output. Validate assumptions, identify missing context, "
        "and strengthen the plan with relevant facts or cautions.\n\n"
        f"User request:\n{user_input}\n\n"
        f"Planner output:\n{plan}\n\n"
        "Output three sections exactly: Findings, Gaps, Recommendations."
    )
    researcher_input = shared_history + [{"role": "user", "content": researcher_prompt}]
    researcher_result = Runner.run_sync(research_agent, researcher_input)
    research = str(researcher_result.final_output)
    yield "researcher", research

    execution_prompt = (
        "Use the planner and researcher outputs to create a practical execution package.\n\n"
        f"User request:\n{user_input}\n\n"
        f"Planner output:\n{plan}\n\n"
        f"Research output:\n{research}"
    )
    execution_input = shared_history + [{"role": "user", "content": execution_prompt}]
    execution_result = Runner.run_sync(execution_agent, execution_input)
    execution = str(execution_result.final_output)
    yield "executor", execution
