"""The shape of a built-in exercise."""


def question(topics, difficulty, title, function_name, params,
             statement, rubric, cases,
             solution, return_type="value"):
    return {
        "topics": topics, "difficulty": difficulty, "title": title,
        "function_name": function_name,
        "param_names": [name for name, _ in params],
        "param_types": [kind for _, kind in params],
        "return_type": return_type, "statement": statement, "rubric": rubric,
        "test_cases": [{"input": i, "expected": e} for i, e in cases],
        "reference_solution": solution,
    }
