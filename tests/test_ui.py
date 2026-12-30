from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

import rag.retriever
from agent import step_evaluator_agent as step
from agent.supervisor import DSATreeOrchestrator

MAIN = str(Path(__file__).parent.parent / "app" / "main.py")


@pytest.fixture
def app(monkeypatch):
    monkeypatch.setattr(rag.retriever, "get_retriever", lambda: None)
    monkeypatch.setattr(DSATreeOrchestrator, "send_message",
                        lambda self, text, attachments="": f"reply to {text}")
    at = AppTest.from_file(MAIN, default_timeout=60).run()
    assert not at.exception
    return at


def test_chats_with_the_same_first_message_are_kept_apart(app):
    for _ in range(2):
        app.button(key="sidebar_new_chat").click().run()
        app.chat_input[0].set_value("hello").run()
    assert not app.exception
    chats = list(app.session_state.chat_sessions.values())
    assert [len(c["messages"]) for c in chats] == [2, 2]
    app.button(key=f"history_{chats[0]['id']}").click().run()
    assert app.session_state.chat["orchestrator"] is chats[0]["orchestrator"]


def test_new_question_resets_editor_and_errors_stay_visible(app, monkeypatch):
    def fill(state):
        return {"question": step.pick_question(state["topic"], state["difficulty"], state["avoid_titles"])}

    class Graph:
        invoke = staticmethod(fill)
    monkeypatch.setattr(step, "graph", Graph)

    app.button(key="sidebar_code").click().run()
    app.button(key="code_new_question_button").click().run()
    assert not app.exception
    app.text_area[0].set_value("my old code").run()
    app.button(key="code_new_question_button").click().run()
    assert app.text_area[0].value.startswith("def ")

    class Broken:
        @staticmethod
        def invoke(_):
            raise RuntimeError("model is down")
    monkeypatch.setattr(step, "graph", Broken)
    app.button(key="code_new_question_button").click().run()
    assert "model is down" in app.error[0].value
