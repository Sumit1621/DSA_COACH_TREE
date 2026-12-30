import json

import pytest
from starlette.testclient import TestClient

from backend.practice.questions import QUESTIONS
from backend.agents.supervisor import CoachOrchestrator
from backend import startup
from backend.server import app, learners


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(startup, "start", lambda: None)
    learners.clear()
    with TestClient(app, base_url="http://localhost", raise_server_exceptions=False) as c:
        yield c


def send(client, text, chat_id="", files=None):
    r = client.post("/api/chat", data={"message": text, "chat_id": chat_id}, files=files)
    return [json.loads(line) for line in r.text.splitlines()]


def test_chat_streams_and_is_kept(client, monkeypatch):
    def stream(self, text, attachments=""):
        yield {"type": "delta", "text": "Hel"}
        yield {"type": "delta", "text": "lo " + attachments}
    monkeypatch.setattr(CoachOrchestrator, "stream_message", stream)
    events = send(client, "hi", files=[("files", ("n.txt", b"splay trees", "text/plain"))])
    assert [e["type"] for e in events] == ["chat", "delta", "delta", "done"]
    send(client, "again", events[0]["id"])
    (chat,) = client.get("/api/state").json()["chats"]
    assert len(chat["messages"]) == 4 and "splay" in chat["messages"][1]["content"]
    client.delete(f"/api/chats/{chat['id']}")
    assert client.get("/api/state").json()["chats"] == []


def test_chat_failure_is_reported(client, monkeypatch):
    def stream(self, text, attachments=""):
        raise RuntimeError("model is down")
        yield
    monkeypatch.setattr(CoachOrchestrator, "stream_message", stream)
    assert send(client, "hi")[-1] == {"type": "error", "text": "model is down"}


def test_practice_round_trip(client):
    assert client.post("/api/practice/submit", json={"code": "x"}).status_code == 409
    q = client.post("/api/practice/new", json={"topic": "Heap", "difficulty": "easy"}).json()
    assert "reference_solution" not in json.dumps(q) and q["examples"]
    solution = next(b["reference_solution"] for b in QUESTIONS if b["title"] == q["title"])
    assert client.post("/api/practice/submit", json={"code": solution}).json()["verdict"] == "CORRECT"
    assert client.get("/api/state").json()["question"]["solved"]


def test_bad_requests_and_foreign_hosts_are_refused(client):
    assert client.post("/api/practice/new", json={"topic": "x", "difficulty": "easy"}).status_code == 400
    assert client.post("/api/practice/new", content="no").status_code == 400
    assert client.get("/", headers={"host": "evil.example"}).status_code == 400
    page = client.get("/")
    assert page.status_code == 200 and "Content-Security-Policy" in page.headers


def test_learners_do_not_share_chats(client, monkeypatch):
    monkeypatch.setattr(CoachOrchestrator, "stream_message", lambda *a: iter([{"type": "delta", "text": "x"}]))
    send(client, "private")
    client.cookies.clear()
    assert client.get("/api/state").json()["chats"] == []


def test_open_a_problem_by_title(client):
    listed = client.get("/api/state").json()["exercises"]
    assert len(listed) == len(QUESTIONS)
    q = client.post("/api/practice/new", json={"title": "Two Sum"}).json()
    assert (q["title"], q["topic"], q["difficulty"]) == ("Two Sum", "Array", "easy")
    assert client.post("/api/practice/new", json={"title": "No such"}).status_code == 404
