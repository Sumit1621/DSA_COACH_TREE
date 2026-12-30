"""
Execute submitted code in a separate process with a hard time limit.

A thread cannot be stopped, so an infinite loop used to hang the app
forever. A process can be killed.

SECURITY NOTE: this protects the app from hangs, crashes and exit() calls,
and hides the app's environment variables (such as DB_PASSWORD). It is not
a full sandbox against deliberately malicious code.
"""
import json
import os
import subprocess
import sys
import tempfile

# Real time, including starting Python, which is slow on a busy laptop. On
# Linux the worker also limits itself to 5 seconds of processor time.
TIMEOUT_SECONDS = 15
TIMED_OUT = {"error": "Timed out (possible infinite loop)."}
SIGXCPU = 24  # not defined in Python's signal module on Windows
_WORKER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "worker.py")


def run_tests(code, function_name, test_cases, param_types, return_type="value"):
    """
    test_cases: [{"input": [arg1, ...], "expected": ...}]
    param_types: "tree", "linked_list" or "value" for each argument. Trees are
    written as level-order lists and linked lists as plain lists; they reach
    the student as TreeNode and ListNode objects.

    Returns {"results": [...]} or {"error": "..."}.
    """
    job = {
        "code": code, "function_name": function_name, "test_cases": test_cases,
        "param_types": param_types, "return_type": return_type,
    }
    env = {k: os.environ[k] for k in ("SYSTEMROOT", "TEMP", "TMP", "LANG") if k in os.environ}

    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        try:
            done = subprocess.run(
                [sys.executable, "-I", _WORKER],
                input=json.dumps(job).encode(),
                capture_output=True,
                timeout=TIMEOUT_SECONDS,
                cwd=folder,
                env=env,
            )
        except subprocess.TimeoutExpired:
            return TIMED_OUT

    if done.returncode == -SIGXCPU:
        return TIMED_OUT
    try:
        return json.loads(done.stdout)
    except ValueError:
        return {"error": "The code crashed or used too much memory."}
