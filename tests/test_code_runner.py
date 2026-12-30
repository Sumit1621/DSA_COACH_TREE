import time

from backend.practice.runner import TIMEOUT_SECONDS, run_tests

DEPTH = [{"input": [[]], "expected": 0}, {"input": [[1, 2, None, 3]], "expected": 3}]


def run(code, cases=DEPTH, types=("tree",), returns="value", name="f"):
    return run_tests(code, name, cases, list(types), returns)


def test_student_gets_real_tree_nodes_whatever_the_function_is_called():
    out = run("def f(root):\n    return 1 + max(f(root.left), f(root.right)) if root else 0")
    assert all(r["passed"] for r in out["results"])


def test_infinite_loop_is_stopped():
    start = time.time()
    assert "Timed out" in run("while True: pass")["error"]
    assert time.time() - start < TIMEOUT_SECONDS + 10


def test_exit_prints_and_errors_do_not_break_the_run():
    assert "SystemExit" in run("import sys\nsys.exit()")["error"]
    assert "No function named" in run("x = 1")["error"]
    assert "SyntaxError" in run("def f(:")["error"]
    out = run("def f(root):\n    print('hello')\n    return root.val")
    assert "AttributeError" in out["results"][0]["actual"]


def test_database_password_is_hidden(monkeypatch):
    monkeypatch.setenv("DB_PASSWORD", "secret")
    out = run("import os\ndef f(x):\n    return os.environ.get('DB_PASSWORD')",
              [{"input": [1], "expected": None}], ["value"])
    assert out["results"][0]["passed"]


def test_one_is_not_true_and_cycles_are_reported():
    assert not run("def f(x): return 1", [{"input": [1], "expected": True}], ["value"])["results"][0]["passed"]
    out = run("def f(r):\n    r.left = r\n    return r", [{"input": [[1]], "expected": [1]}], returns="tree")
    assert "cycle" in out["results"][0]["actual"]


def test_linked_lists_arrive_as_nodes():
    out = run("def f(head):\n    return head.next if head else None",
              [{"input": [[]], "expected": []}, {"input": [[1, 2]], "expected": [2]}],
              ["linked_list"], "linked_list")
    assert all(r["passed"] for r in out["results"])
