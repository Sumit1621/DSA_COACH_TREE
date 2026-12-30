"""
The built-in exercise bank.

tests/test_questions.py runs every reference solution against its test cases.
"""
import random

from backend.practice.core_questions import QUESTIONS as CORE
from backend.practice.tree_questions import QUESTIONS as TREES

QUESTIONS = CORE + TREES
TOPICS = ["Any topic"] + list(dict.fromkeys(topic for q in QUESTIONS for topic in q["topics"]))
DIFFICULTIES = ["easy", "medium", "hard"]


def pick_question(topic, difficulty, avoid_titles=()):
    """Closest match for the topic and difficulty, preferring unseen ones."""
    pool = [q for q in QUESTIONS if q["difficulty"] == difficulty] or QUESTIONS
    pool = [q for q in pool if topic in q["topics"]] or pool
    pool = [q for q in pool if q["title"] not in avoid_titles] or pool
    return random.choice(pool)


def find_question(title):
    """The built-in question with this title, or None."""
    return next((q for q in QUESTIONS if q["title"] == title), None)
