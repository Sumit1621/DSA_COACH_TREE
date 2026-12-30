import json

import pytest
from langchain_core.messages import AIMessage

from backend.agents import exercise as step
from backend.agents.supervisor import CoachOrchestrator, parse_question_request

GOOD = {
    "title": "Count", "statement": "Count the nodes.", "function_name": "count",
    "param_types": ["tree"], "return_type": "value", "rubric": ["a"],
    "reference_solution": "def count(root):\n    return 1 + count(root.left) + count(root.right) if root else 0",
    "test_cases": [{"input": [[]], "expected": 0}, {"input": [[1]], "expected": 1},
                   {"input": [[1, 2, 3]], "expected": 3}, {"input": [[1, 2]], "expected": 99}],
}


class FakeLLM:
    def __init__(self, *replies):
        self.replies, self.calls = list(replies), 0

    def invoke(self, _):
        self.calls += 1
        return AIMessage(content=self.replies.pop(0) if len(self.replies) > 1 else self.replies[0])


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    def no_search(query):
        raise RuntimeError("offline")
    monkeypatch.setattr(step, "search_notes", no_search)
    # Misleading on purpose: the verdict must come from the tests.
    monkeypatch.setattr(step, "feedback_llm", FakeLLM("This is CORRECT"))


def session(monkeypatch, *replies):
    monkeypatch.setattr(step, "question_llm", FakeLLM(*replies))
    s = step.ExerciseSession()
    s.new_question("Binary Tree", "easy")
    return s


def test_wrong_llm_test_cases_are_dropped(monkeypatch):
    assert len(session(monkeypatch, json.dumps(GOOD)).test_cases) == 3


def test_example_and_repeated_questions_are_rejected(monkeypatch):
    copied = json.dumps(GOOD).replace("count", "count_nodes")
    assert session(monkeypatch, copied).current_question["title"] != "Count"
    s = session(monkeypatch, json.dumps(GOOD))
    s.new_question("Binary Tree", "easy")
    assert s.current_question["title"] != "Count"


def test_bad_question_is_retried_then_replaced(monkeypatch):
    monkeypatch.setattr(step, "MAX_ATTEMPTS", 2)
    assert session(monkeypatch, "not json", json.dumps(GOOD)).function_name == "count"
    s = session(monkeypatch, "not json")
    assert step.question_llm.calls == 2 and len(s.test_cases) >= 3


def test_verdict_comes_from_the_tests(monkeypatch):
    s = session(monkeypatch, json.dumps(GOOD))
    assert "INCORRECT" in s.submit_code("def count(root): return -1") and not s.solved
    assert "PARTIAL" in s.submit_code("def count(root): return 0") and not s.solved
    assert "**CORRECT**" in s.submit_code(f"My answer:\n```python\n{GOOD['reference_solution']}\n```")
    assert s.solved
    s.submit_code("def count(root): return -1")
    assert not s.solved


@pytest.mark.parametrize("text, active, intent", [
    ("What is an AVL tree?", True, "chat"),
    ("Return on investment of heaps?", True, "chat"),
    ("def count(root):\n    # next problem\n    return 1", True, "submit_code"),
    ("give me a hard BST question", False, "new_question"),
    ("Give me a problem to solve", False, "new_question"),
    ("give me an explanation of this problem", True, "chat"),
    ("I'm stuck", True, "hint"),
    ("I'm stuck on understanding heaps", False, "chat"),
])
def test_routing(text, active, intent):
    o = CoachOrchestrator()
    o.exercise.current_question = {"title": "x"} if active else None
    assert o.supervisor_node({"messages": [AIMessage(content=text)]})["mode"] == intent


def test_topic_and_difficulty_are_read_from_the_message():
    assert parse_question_request("give me a hard BST question") == {
        "topic": "Binary Search Tree", "difficulty": "hard"}
    assert parse_question_request("quiz me on binary search")["topic"] == "Binary Search"
    assert parse_question_request("quiz me")["topic"] == "Any topic"


def test_greetings_do_not_reach_the_model():
    from backend.agents.supervisor import GREETING_REPLY, CoachOrchestrator
    coach = CoachOrchestrator()
    assert coach.send_message("Hello!") == GREETING_REPLY
    assert list(coach.stream_message("thank you")) == [{"type": "delta", "text": GREETING_REPLY}]
    state = {"messages": [type("M", (), {"content": "hi, what is a heap?"})()]}
    assert coach.supervisor_node(state)["mode"] == "chat"


def test_coach_searches_before_answering(monkeypatch):
    from langchain_core.language_models.fake_chat_models import GenericFakeChatModel
    from langchain_core.messages import AIMessage
    from backend.agents import coach
    from backend.agents.supervisor import CoachOrchestrator

    queries = []

    def search(query):
        queries.append(query)
        return [{"source": "notes/trees.md", "text": "AVL trees rotate."}]
    monkeypatch.setattr(coach, "search_notes", search)
    monkeypatch.setattr(coach, "llm", GenericFakeChatModel(
        messages=iter([AIMessage("By rotating."), AIMessage("Because.")])))

    chat = CoachOrchestrator()
    events = list(chat.stream_message("How does an AVL tree rebalance itself?", "my file"))
    assert {"type": "sources", "sources": [{"file": "notes/trees.md", "text": "AVL trees rotate."}]} in events
    assert "".join(e["text"] for e in events if e["type"] == "delta") == "By rotating."
    chat.send_message("why?")
    # Attachments stay out of the search; a follow-up includes its question.
    assert queries == ["How does an AVL tree rebalance itself?",
                       "How does an AVL tree rebalance itself? why?"]
