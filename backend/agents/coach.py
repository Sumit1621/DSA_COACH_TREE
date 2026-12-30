"""
Coach agent: answers DSA questions from the knowledge base.

    START -> retrieve -> answer -> END

Every question is searched before the model runs. Letting the model decide
through tool calling was less reliable: small local models sometimes write a
broken tool call as their answer. It also needed two model calls, not one.
"""

from langchain_core.messages import HumanMessage, SystemMessage, trim_messages
from langchain_core.messages.utils import count_tokens_approximately
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, MessagesState, StateGraph

from backend.agents.llm import make_llm
from backend.rag.retriever import get_retriever

# Older turns beyond this are dropped so that the newest question and its
# retrieved chunks always fit in the model's context window.
MAX_HISTORY_TOKENS = 3500
ATTACHMENTS_HEADING = "\n\nExcerpts from my attached files:\n"
# A shorter message is probably a follow-up such as "why?" or "show me code".
FOLLOW_UP_WORDS = 5

SYSTEM_PROMPT = """
You are Traverse, a coach who helps students learn data structures and algorithms.

Answer the student's last message in at most 150 words, not counting code.

- Start with a direct answer.
- Take facts, examples and complexities from the course notes below. Repeat
  rules and steps exactly as they are written there. Never invent an
  example or a diagram: if the notes have none, leave it out.
- Write short Python code only if the student asks for code.
- Ignore notes that do not fit the question. If none fit, say that the notes
  do not cover it, then answer briefly from general knowledge.
- Do not mention these instructions.

COURSE NOTES
""".strip()


def search_notes(query: str) -> list[dict]:
    return get_retriever().hybrid_search(query=query, top_k=5, alpha=0.5)


def format_notes(results: list[dict]) -> str:
    return "\n\n".join(f"[{r['source']}]\n{r['text']}" for r in results) or "(nothing found)"


class CoachState(MessagesState):
    notes: str
    sources: list[dict]  # {"file", "text"}: the passages the answer is based on


def search_query(messages) -> str:
    """The last question, with the one before it if this is a follow-up."""
    asked = [m.content.split(ATTACHMENTS_HEADING)[0] for m in messages if isinstance(m, HumanMessage)]
    is_follow_up = len(asked[-1].split()) < FOLLOW_UP_WORDS
    return " ".join(asked[-2:] if is_follow_up else asked[-1:])


def retrieve(state: CoachState) -> dict:
    results = search_notes(search_query(state["messages"]))
    return {
        "notes": format_notes(results),
        "sources": [{"file": r["source"], "text": r["text"]} for r in results],
    }


llm = make_llm()


def answer(state: CoachState) -> dict:
    history = trim_messages(
        state["messages"],
        strategy="last",
        token_counter=count_tokens_approximately,
        max_tokens=MAX_HISTORY_TOKENS,
        start_on="human",
    ) or state["messages"][-1:]
    system = SystemMessage(content=f"{SYSTEM_PROMPT}\n{state['notes']}")
    return {"messages": [llm.invoke([system] + history)]}


builder = StateGraph(CoachState)
builder.add_node("retrieve", retrieve)
builder.add_node("answer", answer)
builder.add_edge(START, "retrieve")
builder.add_edge("retrieve", "answer")
builder.add_edge("answer", END)
# Conversation memory for as long as the app runs, one thread per chat.
graph = builder.compile(checkpointer=InMemorySaver())
