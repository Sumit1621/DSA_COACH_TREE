"""
Exercise agent: sets coding exercises, grades answers and gives hints.

  1. NEW QUESTION     generate -> check -> (retry | built-in question)
                      A LangGraph workflow. The LLM writes a question, test
                      cases and a hidden reference solution as structured
                      JSON. The question is only shown if running that
                      solution confirms the test cases; otherwise the
                      student would be graded against wrong answers.

                          START -> generate -> check --ok--> END
                                      ^          |
                                      +--retry---+--failed--> fallback -> END

  2. CODE SUBMISSION  The code is executed and the verdict comes from the
                      test results. The LLM only explains it.

  3. HINT REQUEST     One Socratic hint, never the solution.
"""

import ast
import json
import logging
import re
from typing import Any, Literal, Optional, TypedDict

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.graph import END, START, StateGraph
from pydantic import BaseModel, Field

from backend.practice.runner import run_tests
from backend.agents.llm import make_llm
from backend.practice.questions import find_question, pick_question
from backend.agents.coach import format_notes, search_notes

logger = logging.getLogger(__name__)

# One LLM attempt, then a built-in question: on a CPU each attempt can take
# over a minute. Raise this when using a larger or faster model.
MAX_ATTEMPTS = 1
MIN_TEST_CASES = 3


# ============================================================
# 1. QUESTION GENERATION
# ============================================================
ValueKind = Literal["tree", "linked_list", "value"]


class TestCase(BaseModel):
    input: list[Any] = Field(description="one entry per function parameter")
    expected: Any


class Question(BaseModel):
    title: str
    statement: str
    function_name: str
    param_types: list[ValueKind]
    return_type: ValueKind
    reference_solution: str
    test_cases: list[TestCase]
    rubric: list[str]


QUESTION_PROMPT = """
You write Python coding exercises about data structures and algorithms.

Write ONE exercise where the student implements a single function.
Never ask a theory question.

Fields:
- title: short name of the exercise
- statement: what the function must do, including what to return for empty
  input. Do not reveal how to solve it.
- function_name: snake_case name of the function
- param_types: one entry per parameter: "tree" for a tree root,
  "linked_list" for the head of a linked list, "value" for anything else
- return_type: what the function returns, using the same three words
- reference_solution: complete correct Python code defining the function
- test_cases: 4 cases, including empty or minimal input
- rubric: 3 short points that a good solution satisfies

TreeNode (.val, .left, .right) and ListNode (.val, .next) are already
defined. In test_cases, write a tree as a level-order list with null for a
missing child, and a linked list as a plain list. "input" is a list with one entry per parameter.

Example of the format only. Never write an exercise about counting nodes:
function_name: "count_nodes", param_types: ["tree"], return_type: "value"
reference_solution: "def count_nodes(root):\\n    if root is None:\\n        return 0\\n    return 1 + count_nodes(root.left) + count_nodes(root.right)"
test_cases: [{"input": [[]], "expected": 0}, {"input": [[1]], "expected": 1},
{"input": [[1, 2, 3]], "expected": 3}, {"input": [[1, 2, null, 3]], "expected": 3}]
""".strip()

# Temperature above 0: otherwise the same topic always gives the same question.
question_llm = make_llm(temperature=0.7, format=Question.model_json_schema(), num_predict=800)


class QuestionState(TypedDict, total=False):
    topic: str
    difficulty: str
    avoid_titles: list
    attempts: int
    raw: str
    question: Optional[dict]


def check_question(raw: str) -> Optional[dict]:
    """
    Parse the LLM's question and prove its test cases by running the
    reference solution. Returns None if the question cannot be trusted.
    """
    try:
        data = Question.model_validate_json(raw).model_dump()
        functions = {
            node.name: [arg.arg for arg in node.args.args]
            for node in ast.parse(data["reference_solution"]).body
            if isinstance(node, ast.FunctionDef)
        }
    except (ValueError, SyntaxError) as error:
        logger.info("Rejected question: %s", error)
        return None

    names = functions.get(data["function_name"])
    count = len(data["param_types"])
    if not names or len(names) != count or not data["statement"].strip():
        logger.info("Rejected question: function signature does not match")
        return None

    cases = [case for case in data["test_cases"] if len(case["input"]) == count
             and all(isinstance(value, list) or value is None
                     for value, kind in zip(case["input"], data["param_types"]) if kind != "value")]

    outcome = run_tests(data["reference_solution"], data["function_name"], cases,
                        data["param_types"], data["return_type"])
    # Keep only the cases where the solution and the stated answer agree.
    data["test_cases"] = [
        case for case, result in zip(cases, outcome.get("results", [])) if result["passed"]
    ]
    # If every answer is the same, `return 0` would pass.
    answers = {json.dumps(case["expected"]) for case in data["test_cases"]}
    if len(data["test_cases"]) < MIN_TEST_CASES or len(answers) < 2:
        logger.info("Rejected question: test cases could not be confirmed")
        return None

    data["param_names"] = names
    return data


def generate_node(state: QuestionState) -> dict:
    topic, difficulty = state["topic"], state["difficulty"]
    try:
        context = format_notes(search_notes(f"{difficulty} {topic} coding problem"))[:2500]
    except Exception as error:
        logger.warning("Generating without knowledge-base context: %s", error)
        context = "(not available)"

    request = (
        f"Topic: {topic}\nDifficulty: {difficulty}\n"
        f"Do not repeat these exercises: {', '.join(state['avoid_titles']) or 'none'}\n\n"
        f"Knowledge-base material for inspiration:\n{context}"
    )
    response = question_llm.invoke([SystemMessage(content=QUESTION_PROMPT), HumanMessage(content=request)])
    return {"raw": response.content, "attempts": state.get("attempts", 0) + 1}


def check_node(state: QuestionState) -> dict:
    question = check_question(state["raw"])
    if question:
        seen = {title.lower() for title in state["avoid_titles"]}
        # Small models tend to hand back the example from the prompt.
        copied = re.fullmatch(r"count_(\w+_)?nodes?(_\w+)?", question["function_name"])
        if copied or question["title"].lower() in seen:
            logger.info("Rejected question: repeated or copied from the prompt")
            question = None
    return {"question": question}


def fallback_node(state: QuestionState) -> dict:
    return {"question": pick_question(state["topic"], state["difficulty"], state["avoid_titles"])}


def route_after_check(state: QuestionState) -> str:
    if state["question"]:
        return END
    return "generate" if state["attempts"] < MAX_ATTEMPTS else "fallback"


builder = StateGraph(QuestionState)
builder.add_node("generate", generate_node)
builder.add_node("check", check_node)
builder.add_node("fallback", fallback_node)
builder.add_edge(START, "generate")
builder.add_edge("generate", "check")
builder.add_conditional_edges("check", route_after_check, ["generate", "fallback", END])
builder.add_edge("fallback", END)
graph = builder.compile()


# ============================================================
# 2. FEEDBACK AND HINTS
# ============================================================
feedback_llm = make_llm()

FEEDBACK_PROMPT = """
You are a friendly DSA coding coach. The student's code has already been
executed and the verdict is final. Explain it in 2-3 sentences.

- Use only the given test results. Do not contradict the verdict.
- If tests failed, point at the likely mistake.
- If all passed, comment on the approach and its time complexity.
- Never write replacement code or the full solution.
""".strip()

HINT_PROMPT = """
You are a DSA coding coach. Give EXACTLY ONE short Socratic hint (1-3
sentences) for the student's current problem, as a guiding question where
possible. Never give code, pseudocode, the full algorithm or the answer.
Return only the hint.
""".strip()


def extract_code(text: str) -> str:
    """Code from a ```fenced``` chat message, or the text unchanged."""
    match = re.search(r"```(?:python|py)?[ \t]*\n(.*?)```", text, re.DOTALL | re.IGNORECASE)
    return match.group(1) if match else text


def format_results(outcome: dict) -> str:
    if "error" in outcome:
        return f"Execution error: {outcome['error']}"
    results = outcome["results"]
    lines = [f"{sum(r['passed'] for r in results)}/{len(results)} test cases passed."]
    for i, r in enumerate(results, start=1):
        shown = ", ".join(json.dumps(value) for value in r["input"])
        lines.append(
            f"Test {i}: {'PASS' if r['passed'] else 'FAIL'} | input={shown} "
            f"expected={json.dumps(r['expected'])} got={json.dumps(r['actual'])[:300]}"
        )
    return "\n".join(lines)


# ============================================================
# 3. SESSION WRAPPER - what the UI calls
# ============================================================
class ExerciseSession:
    """
    One learner's practice session.

        session = ExerciseSession()
        session.new_question(topic="Binary Search Tree")
        session.submit_code(user_code)
        session.request_hint()
    """

    def __init__(self):
        self.current_question = None
        self.hint_count = 0
        self.solved = False
        self.seen_titles = []

    @property
    def rubric(self):
        return (self.current_question or {}).get("rubric")

    @property
    def test_cases(self):
        return (self.current_question or {}).get("test_cases")

    @property
    def function_name(self):
        return (self.current_question or {}).get("function_name")

    @property
    def signature(self):
        q = self.current_question
        return f"def {q['function_name']}({', '.join(q['param_names'])}):" if q else ""

    def new_question(self, topic: str = "Any topic", difficulty: str = "easy",
                     use_llm: bool = True, title: str = "") -> str:
        """
        Set a new question and return it as Markdown.

        use_llm=False takes a built-in question, which is instant.
        title opens that built-in question.
        """
        avoid = self.seen_titles[-10:]
        if title:
            question = find_question(title)
            topic, difficulty = question["topics"][0], question["difficulty"]
            result = {"question": question}
        elif use_llm:
            result = graph.invoke({"topic": topic, "difficulty": difficulty, "avoid_titles": avoid})
        else:
            result = {"question": pick_question(topic, difficulty, avoid)}
        # Assigned only on success, so a failure never mixes two questions.
        self.current_question = {**result["question"], "topic": topic, "difficulty": difficulty}
        self.seen_titles.append(self.current_question["title"])
        self.solved = False
        self.hint_count = 0
        return (
            f"### {self.current_question['title']}\n\n{self.current_question['statement']}\n\n"
            f"```python\n{self.signature}\n```"
        )

    def grade(self, code: str) -> dict:
        """
        Run the code against the tests. No LLM involved, so this is fast.
        Returns {"verdict", "results" | "error"}.
        """
        question = self.current_question
        outcome = run_tests(code, question["function_name"], question["test_cases"],
                            question["param_types"], question["return_type"])

        passed = [r["passed"] for r in outcome.get("results", [])]
        if passed and all(passed):
            verdict = "CORRECT"
        elif any(passed):
            verdict = "PARTIAL"
        else:
            verdict = "INCORRECT"
        self.solved = verdict == "CORRECT"
        return {"verdict": verdict, **outcome}

    def explain(self, code: str, graded: dict) -> str:
        """Ask the LLM to explain a result from grade()."""
        question = self.current_question
        prompt = (
            f"Problem:\n{question['statement']}\n\nStudent code:\n```python\n{code}\n```\n\n"
            f"Verdict: {graded['verdict']}\n\nTest results:\n{format_results(graded)}"
        )
        try:
            return feedback_llm.invoke(
                [SystemMessage(content=FEEDBACK_PROMPT), HumanMessage(content=prompt)]
            ).content.strip()
        except Exception as error:
            return f"(Feedback is unavailable: {error})"

    def submit_code(self, code: str) -> str:
        """Run the code and return the verdict, feedback and test results."""
        if not self.current_question:
            return "Please generate a coding question first."

        code = extract_code(code)
        graded = self.grade(code)
        return (
            f"**{graded['verdict']}**\n\n{self.explain(code, graded)}\n\n"
            f"```text\n{format_results(graded)}\n```"
        )

    def request_hint(self) -> str:
        if not self.current_question:
            return "Please generate a coding question first."

        question = self.current_question
        prompt = (
            f"Title: {question['title']}\nProblem: {question['statement']}\n"
            f"Difficulty: {question['difficulty']}\nFunction: {self.signature}\n"
            f"Good solutions: {'; '.join(question['rubric'])}\n"
            f"Hints already given: {self.hint_count}"
        )
        try:
            hint = feedback_llm.invoke(
                [SystemMessage(content=HINT_PROMPT), HumanMessage(content=prompt)]
            ).content.strip()
        except Exception as error:
            return f"Unable to generate a hint: {error}"
        self.hint_count += 1
        return hint


# ============================================================
# QUICK MANUAL TEST: python -m backend.agents.exercise
# ============================================================
if __name__ == "__main__":
    session = ExerciseSession()
    print(session.new_question(topic="Array", difficulty="easy"))
    print(session.submit_code(f"{session.signature}\n    pass\n"))
    print(session.request_hint())
