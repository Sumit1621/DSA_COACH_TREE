"""Chat in the terminal: python -m backend.cli"""
from backend.agents.supervisor import CoachOrchestrator


def main():
    coach = CoachOrchestrator()
    print("Traverse. Type 'exit' to stop.")
    while True:
        try:
            question = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if question.lower() in {"exit", "quit"}:
            break
        if not question:
            continue
        try:
            print(f"\nCoach: {coach.send_message(question)}")
        except Exception as error:
            print(f"\nError: {error}")


if __name__ == "__main__":
    main()
