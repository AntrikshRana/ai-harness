import argparse
import sys

from app.main import app
from app.harness.memory_manager import MemoryManager


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Chat with the Adaptive Multi-LLM Harness."
    )
    parser.add_argument(
        "prompt",
        nargs="?",
        help="Send one prompt instead of starting interactive chat.",
    )
    parser.add_argument(
        "--session-id",
        default="default",
        help="Conversation session to use (default: default).",
    )
    args = parser.parse_args(argv)

    memory_managers = app.state.memory_managers
    memory_manager = memory_managers.get(args.session_id)
    if memory_manager is None:
        memory_manager = MemoryManager()
        memory_managers[args.session_id] = memory_manager
    orchestrator = app.state.orchestrator
    orchestrator.memory_manager = memory_manager

    if args.prompt is not None:
        return _send_prompt(args.prompt, orchestrator, memory_manager)

    print("Adaptive Multi-LLM Harness — type /exit or /quit to leave.")
    while True:
        try:
            prompt = input("\nYou> ").strip()
        except EOFError:
            print()
            return 0

        if prompt.lower() in {"/exit", "/quit"}:
            return 0
        if not prompt:
            continue

        _send_prompt(prompt, orchestrator, memory_manager)


def _send_prompt(prompt: str, orchestrator, memory_manager) -> int:
    if not prompt.strip():
        print("Harness error: prompt cannot be empty", file=sys.stderr)
        return 2

    try:
        response = orchestrator.run(prompt)
    except (KeyError, RuntimeError, ValueError) as exc:
        print(f"Harness error: {exc}", file=sys.stderr)
        return 1

    memory_manager.add_turn(prompt, response)
    details = [
        value
        for value in (
            getattr(orchestrator, "last_task", None),
            getattr(orchestrator, "last_model", None),
        )
        if value
    ]
    if details:
        print(f"\n[{' -> '.join(details)}]")
    print(f"\nHarness> {response}")
    return 0
