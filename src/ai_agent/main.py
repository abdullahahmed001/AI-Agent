from __future__ import annotations

from ai_agent.agent import run_agent, run_multi_agent_workflow
from ai_agent.config import get_model_name, get_openai_api_key


def main() -> None:
    get_openai_api_key()
    model_name = get_model_name()
    print(f"Python AI agent ready. Model: {model_name}")
    print("Modes: 'chat <message>' or 'workflow <goal>'")
    print("Type 'exit' to quit.\n")

    history: list[dict[str, str]] = []

    while True:
        user_input = input("You> ").strip()
        if not user_input:
            continue
        if user_input.lower() in {"exit", "quit"}:
            print("Goodbye.")
            break

        if user_input.startswith("workflow "):
            goal = user_input[len("workflow "):].strip()
            result = run_multi_agent_workflow(goal, history)
            print(f"\n{result.render()}\n")
            history.append({"role": "user", "content": goal})
            history.append({"role": "assistant", "content": result.render()})
            continue

        if user_input.startswith("chat "):
            user_input = user_input[len("chat "):].strip()

        result = run_agent(user_input, history)
        print(f"\nAgent> {result.final_output}\n")
        history = result.to_input_list()


if __name__ == "__main__":
    main()
