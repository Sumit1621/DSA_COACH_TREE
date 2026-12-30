"""
Supervisor: decides which agent handles a chat message.

    message -> supervisor -> exercise agent   (new exercise, code, hint)
                          -> coach agent      (everything else)

Routing is rule-based, so it is instant and predictable.
"""

import re
import uuid

from langchain_core.messages import AIMessage, AIMessageChunk, HumanMessage
from langgraph.graph import END, MessagesState, StateGraph

from backend.agents.coach import ATTACHMENTS_HEADING, graph as coach_graph
from backend.agents.exercise import ExerciseSession

NEW_QUESTION = re.compile(
    r"\bquiz me\b|\bpractice (question|problem)"
    r"|\b(give|ask|generate|create|get|want|new|next|another)\b(\s+[\w-]+){0,5}?\s+(question|problem|challenge)s?\b"
)
# "give me an explanation of this problem" is not a request for a new one.
NOT_NEW_QUESTION = re.compile(r"\b(answer|explain|explanation|solution|help)\b")
HINT = re.compile(r"\bhints?\b|\bstuck\b|\bhelp me with this\b")
CODE = re.compile(r"```|^\s*(def\s+\w+\s*\(|class\s+\w+\s*[:(])", re.MULTILINE)

TOPICS = [
    (r"\bavl\b", "AVL Tree"),
    (r"\bbst\b|\bbinary search tree", "Binary Search Tree"),
    (r"\bbinary search\b", "Binary Search"),
    (r"\blinked[- ]?list", "Linked List"),
    (r"\bheap|\bpriority queue", "Heap"),
    (r"\bstack|\bqueue", "Stack and Queue"),
    (r"\bgraph|\b[bd]fs\b", "Graph"),
    (r"\bdynamic programming|\bdp\b|\bmemoi[sz]", "Dynamic Programming"),
    (r"\btravers|\b(in|pre|post|level)[- ]?order\b", "Tree Traversal"),
    (r"\btree recurs", "Tree Recursion"),
    (r"\btree", "Binary Tree"),
    (r"\bsort", "Sorting"),
    (r"\brecurs|\bbacktrack", "Recursion"),
    (r"\bstring|\bpalindrome|\banagram", "String"),
    (r"\barray|\bhash|\btwo[- ]pointer|\bsliding window", "Array"),
]


# Answered without the LLM: small models search the notes even for "hello".
GREETING = re.compile(
    r"\s*(hi+|hey+|hello+|good (morning|afternoon|evening)|thanks?( you)?|thank you|ok(ay)?|bye)"
    r"( there| coach| so much)?[\s!.,]*", re.IGNORECASE,
)
GREETING_REPLY = (
    "Hello! Ask me about any data structure or algorithm, or say "
    "**give me an easy array question** to practise."
)


def parse_question_request(text: str) -> dict:
    """Topic and difficulty mentioned in e.g. "give me a hard BST question"."""
    text = text.lower()
    difficulty = re.search(r"\b(easy|medium|hard)\b", text)
    return {
        "topic": next((name for pattern, name in TOPICS if re.search(pattern, text)), "Any topic"),
        "difficulty": difficulty.group(1) if difficulty else "easy",
    }


def with_attachments(text: str, attachments: str) -> str:
    if not attachments:
        return text
    return f"{text}{ATTACHMENTS_HEADING}{attachments}"


class OrchestratorState(MessagesState):
    attachments: str  # excerpts from files attached in the chat
    mode: str  # "new_question" | "submit_code" | "hint" | "greeting" | "chat"


class CoachOrchestrator:
    """One chat: its conversation memory and its own exercise session."""

    def __init__(self):
        self.exercise = ExerciseSession()
        self.config = {"configurable": {"thread_id": str(uuid.uuid4())}}
        self.graph = self._build_graph()

    def _build_graph(self):
        builder = StateGraph(OrchestratorState)
        builder.add_node("supervisor", self.supervisor_node)
        builder.add_node("coach", self.coach_node)
        builder.add_node("exercise", self.exercise_node)
        builder.add_node("greeting", lambda state: {"messages": [AIMessage(content=GREETING_REPLY)]})
        builder.set_entry_point("supervisor")
        builder.add_conditional_edges(
            "supervisor",
            lambda state: {"chat": "coach", "greeting": "greeting"}.get(state["mode"], "exercise"),
            ["coach", "exercise", "greeting"],
        )
        builder.add_edge("coach", END)
        builder.add_edge("exercise", END)
        builder.add_edge("greeting", END)
        return builder.compile()

    def supervisor_node(self, state: OrchestratorState) -> dict:
        raw = state["messages"][-1].content
        text = raw.lower()
        active = self.exercise.current_question is not None

        # Code first: a comment such as "# next problem" must not reroute it.
        if active and CODE.search(raw):
            mode = "submit_code"
        elif NEW_QUESTION.search(text) and not NOT_NEW_QUESTION.search(text):
            mode = "new_question"
        elif GREETING.fullmatch(raw):
            mode = "greeting"
        elif active and HINT.search(text):
            mode = "hint"
        else:
            # Includes ordinary questions asked while practising.
            mode = "chat"
        return {"mode": mode}

    def coach_node(self, state: OrchestratorState) -> dict:
        text = with_attachments(state["messages"][-1].content, state.get("attachments"))
        result = coach_graph.invoke({"messages": [HumanMessage(content=text)]}, config=self.config)
        return {"messages": [AIMessage(content=result["messages"][-1].content)]}

    def exercise_node(self, state: OrchestratorState) -> dict:
        text = state["messages"][-1].content
        if state["mode"] == "new_question":
            answer = self.exercise.new_question(**parse_question_request(text))
        elif state["mode"] == "hint":
            answer = self.exercise.request_hint()
        else:
            answer = self.exercise.submit_code(text)
        return {"messages": [AIMessage(content=answer)]}

    def send_message(self, text: str, attachments: str = "") -> str:
        """Return the complete answer."""
        result = self.graph.invoke({
            "messages": [HumanMessage(content=text)], "attachments": attachments,
        })
        return result["messages"][-1].content

    def stream_message(self, text: str, attachments: str = ""):
        """
        Yield the answer as it is written:
        {"type": "status" | "sources" | "delta", ...}
        """
        state = {"messages": [HumanMessage(content=text)]}
        state.update(self.supervisor_node(state))

        if state["mode"] == "greeting":
            yield {"type": "delta", "text": GREETING_REPLY}
            return
        if state["mode"] != "chat":
            yield {"type": "status", "text": "Working on your exercise"}
            yield {"type": "delta", "text": self.exercise_node(state)["messages"][-1].content}
            return

        yield {"type": "status", "text": "Searching the notes"}
        message = HumanMessage(content=with_attachments(text, attachments))
        for kind, data in coach_graph.stream(
            {"messages": [message]}, config=self.config, stream_mode=["updates", "messages"],
        ):
            if kind == "updates" and "retrieve" in data:
                yield {"type": "sources", "sources": data["retrieve"]["sources"]}
                yield {"type": "status", "text": "Writing the answer"}
            elif kind == "messages" and isinstance(data[0], AIMessageChunk) and data[0].content:
                yield {"type": "delta", "text": data[0].content}
