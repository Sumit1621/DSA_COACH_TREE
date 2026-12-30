import pytest

from backend.practice.runner import run_tests
from backend.practice.questions import DIFFICULTIES, QUESTIONS, TOPICS, pick_question


@pytest.mark.parametrize("q", QUESTIONS, ids=lambda q: q["title"])
def test_reference_solution_passes(q):
    outcome = run_tests(q["reference_solution"], q["function_name"], q["test_cases"],
                        q["param_types"], q["return_type"])
    assert "results" in outcome, outcome
    assert [r for r in outcome["results"] if not r["passed"]] == []


@pytest.mark.parametrize("topic", TOPICS[1:])
@pytest.mark.parametrize("difficulty", DIFFICULTIES)
def test_every_choice_in_the_ui_has_a_question(topic, difficulty):
    q = pick_question(topic, difficulty)
    assert topic in q["topics"] and q["difficulty"] == difficulty
