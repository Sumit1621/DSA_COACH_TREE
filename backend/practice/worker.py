"""
Runs a student's code against test cases, in its own process.

Started by runner.py. Reads one JSON job from stdin and writes one
JSON result to stdout. Uses only the standard library.
"""
import collections
import heapq
import io
import json
import math
import sys
import typing

MAX_NODES = 2000


class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val = val
        self.left = left
        self.right = right


def build_tree(values):
    """Level-order list -> tree. [1, 2, None, 3] is 1 -> 2 -> 3 (all left)."""
    if not values or values[0] is None:
        return None
    nodes = [None if v is None else TreeNode(v) for v in values]
    child = 1
    for node in nodes:
        if node is None:
            continue
        if child < len(nodes):
            node.left = nodes[child]
            child += 1
        if child < len(nodes):
            node.right = nodes[child]
            child += 1
    return nodes[0]


class ListNode:
    def __init__(self, val=0, next=None):
        self.val = val
        self.next = next


def build_linked_list(values):
    head = None
    for value in reversed(values or []):
        head = ListNode(value, head)
    return head


def is_tree_node(value):
    return all(hasattr(value, name) for name in ("val", "left", "right"))


def is_list_node(value):
    return all(hasattr(value, name) for name in ("val", "next"))


def linked_list_to_list(head):
    values = []
    while head is not None:
        values.append(plain(head.val))
        if len(values) > MAX_NODES:
            raise ValueError("The returned list is too long or has a cycle.")
        head = head.next
    return values


def tree_to_list(root):
    """Tree -> level-order list without trailing None values."""
    values, queue = [], collections.deque([root])
    while queue:
        node = queue.popleft()
        if node is None:
            values.append(None)
            continue
        values.append(plain(node.val))
        if len(values) > MAX_NODES:
            raise ValueError("The returned tree is too large or has a cycle.")
        queue += [node.left, node.right]
    while values and values[-1] is None:
        values.pop()
    return values


def plain(value):
    """Convert a result to JSON-friendly data."""
    if value is None or isinstance(value, (bool, int, str)):
        return value
    if isinstance(value, float):
        return value if math.isfinite(value) else repr(value)
    if is_tree_node(value):
        return tree_to_list(value)
    if is_list_node(value):
        return linked_list_to_list(value)
    if isinstance(value, (list, tuple, collections.deque)):
        return [plain(v) for v in value]
    if isinstance(value, (set, frozenset)):
        return sorted((plain(v) for v in value), key=repr)
    if isinstance(value, dict):
        return {str(k): plain(v) for k, v in value.items()}
    return repr(value)


def same(actual, expected):
    if isinstance(actual, list) and isinstance(expected, list):
        return len(actual) == len(expected) and all(map(same, actual, expected))
    if isinstance(actual, dict) and isinstance(expected, dict):
        return actual.keys() == expected.keys() and all(
            same(actual[k], expected[k]) for k in actual
        )
    if isinstance(actual, bool) != isinstance(expected, bool):
        return False
    if isinstance(actual, float) or isinstance(expected, float):
        try:
            return math.isclose(actual, expected, abs_tol=1e-6)
        except TypeError:
            return False
    return actual == expected


def describe(error):
    return f"{type(error).__name__}: {error}"


BUILDERS = {"tree": build_tree, "linked_list": build_linked_list, "value": lambda v: v}


def run(job):
    # Names students commonly use without importing them.
    namespace = {
        "__name__": "student_solution",
        "TreeNode": TreeNode, "ListNode": ListNode, "deque": collections.deque,
        "defaultdict": collections.defaultdict, "collections": collections,
        "heapq": heapq, "math": math,
        "List": typing.List, "Optional": typing.Optional, "Dict": typing.Dict,
        "Tuple": typing.Tuple, "Set": typing.Set, "Any": typing.Any,
    }
    # BaseException: sys.exit() in submitted code must not end the run.
    try:
        exec(compile(job["code"], "solution.py", "exec"), namespace)
    except BaseException as error:
        return {"error": f"Code failed to run: {describe(error)}"}

    function = namespace.get(job["function_name"])
    if not callable(function):
        return {"error": f"No function named '{job['function_name']}' was defined."}

    results = []
    for case in job["test_cases"]:
        expected = case["expected"]
        try:
            args = [
                BUILDERS[kind](value)
                for value, kind in zip(json.loads(json.dumps(case["input"])), job["param_types"])
            ]
            actual = function(*args)
            # An empty tree or list is None in Python but [] in the test data.
            if job["return_type"] != "value":
                actual, expected = actual or None, expected or []
                actual = [] if actual is None else plain(actual)
            else:
                actual = plain(actual)
            passed = same(actual, expected)
        except BaseException as error:
            actual, passed = describe(error), False
        results.append({
            "input": case["input"], "expected": expected,
            "actual": actual, "passed": passed,
        })
    return {"results": results}


def limit_resources():
    """Memory/CPU caps where the OS supports them (Linux, i.e. Docker)."""
    try:
        import resource
        resource.setrlimit(resource.RLIMIT_AS, (512 * 1024 * 1024,) * 2)
        resource.setrlimit(resource.RLIMIT_CPU, (5, 6))
    except (ImportError, ValueError, OSError):
        pass


if __name__ == "__main__":
    job = json.loads(sys.stdin.buffer.read())
    output = sys.stdout.buffer
    sys.stdin, sys.stdout = io.StringIO(), io.StringIO()  # keep student prints out
    limit_resources()
    output.write(json.dumps(run(job)).encode())
    output.flush()
