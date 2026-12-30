import pytest

from agent.code_runner import run_tests
from agent.question_bank import QUESTIONS, pick_question


@pytest.mark.parametrize("q", QUESTIONS, ids=lambda q: q["title"])
def test_reference_solution_passes(q):
    outcome = run_tests(q["reference_solution"], q["function_name"], q["test_cases"],
                        q["param_types"], q["return_type"])
    assert "results" in outcome, outcome
    assert [r for r in outcome["results"] if not r["passed"]] == []


@pytest.mark.parametrize("topic", ["Binary Tree", "Binary Search Tree", "Tree Traversal",
                                   "Tree Recursion", "AVL Tree", "Heap"])
@pytest.mark.parametrize("difficulty", ["easy", "medium", "hard"])
def test_every_choice_in_the_ui_has_a_question(topic, difficulty):
    q = pick_question(topic, difficulty)
    assert topic in q["topics"] and q["difficulty"] == difficulty
