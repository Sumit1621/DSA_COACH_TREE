"""
Traverse - web app
========================
Serves the interface in frontend/ and a small JSON API for it.

Run with: python -m backend.server
"""
import json
import logging
import os
import threading
import uuid
from collections import OrderedDict
from contextlib import asynccontextmanager
from pathlib import Path

from starlette.applications import Starlette
from starlette.concurrency import run_in_threadpool
from starlette.exceptions import HTTPException
from starlette.middleware import Middleware
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import JSONResponse, StreamingResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from backend.agents.exercise import ExerciseSession
from backend.agents.supervisor import CoachOrchestrator
from backend.practice.questions import DIFFICULTIES, QUESTIONS, TOPICS, find_question
from backend.rag.attachments import relevant_excerpts
from backend import startup

logger = logging.getLogger(__name__)

FRONTEND = Path(__file__).parent.parent / "frontend"
COOKIE = "coach_session"
MAX_LEARNERS = 100
MAX_MESSAGE = 20_000
MAX_CODE = 50_000
MAX_FILES = 5
MAX_FILE_BYTES = 10 * 1024 * 1024
SECURITY_HEADERS = {
    "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; base-uri 'none'",
    "X-Content-Type-Options": "nosniff",
    "Cache-Control": "no-cache",
}


# ============================================================
# LEARNERS (kept in memory, one per browser)
# ============================================================
class Learner:
    def __init__(self):
        self.chats = OrderedDict()
        self.practice = ExerciseSession()
        self.last_attempt = None


learners = OrderedDict()
learners_lock = threading.Lock()


def get_learner(request):
    with learners_lock:
        key = request.cookies.get(COOKIE)
        if key not in learners:
            key = str(uuid.uuid4())
            learners[key] = Learner()
            if len(learners) > MAX_LEARNERS:
                learners.popitem(last=False)
        learners.move_to_end(key)
        return key, learners[key]


def reply(key, data):
    response = JSONResponse(data)
    set_cookie(response, key)
    return response


def set_cookie(response, key):
    # SameSite=Strict: other websites cannot run code through this API.
    response.set_cookie(COOKIE, key, httponly=True, samesite="strict", max_age=30 * 24 * 3600)


async def read_json(request):
    try:
        data = await request.json()
    except ValueError:
        data = None
    if not isinstance(data, dict):
        raise HTTPException(400, "Expected a JSON object.")
    return data


# ============================================================
# CHAT
# ============================================================
def chat_view(chat):
    return {"id": chat["id"], "title": chat["title"], "messages": chat["messages"]}


async def post_chat(request):
    """Answer a message as a stream of JSON lines."""
    key, learner = get_learner(request)
    async with request.form(max_files=MAX_FILES) as form:
        text = str(form.get("message", "")).strip()
        chat_id = str(form.get("chat_id", ""))
        files = []
        for upload in form.getlist("files"):
            data = await upload.read(MAX_FILE_BYTES + 1)
            if len(data) > MAX_FILE_BYTES:
                raise HTTPException(413, f"{upload.filename} is larger than 10 MB.")
            files.append((upload.filename or "file", data))
    if not text or len(text) > MAX_MESSAGE:
        raise HTTPException(400, "Write a message of up to 20,000 characters.")

    chat = learner.chats.get(chat_id)
    if chat is None:
        title = " ".join(text.split())
        chat = {
            "id": str(uuid.uuid4()),
            "title": title[:60] + "…" if len(title) > 60 else title,
            "messages": [],
            "orchestrator": CoachOrchestrator(),
        }
        learner.chats[chat["id"]] = chat
    chat["messages"].append({"role": "user", "content": text, "files": [name for name, _ in files]})

    def events():
        answer = {"role": "assistant", "content": "", "sources": []}
        yield {"type": "chat", "id": chat["id"], "title": chat["title"]}
        try:
            excerpts = relevant_excerpts(files, text) if files else ""
            if files and not excerpts:
                yield {"type": "status", "text": "No readable text in the attached files"}
            for event in chat["orchestrator"].stream_message(text, excerpts):
                if event["type"] == "delta":
                    answer["content"] += event["text"]
                elif event["type"] == "sources":
                    answer["sources"] = event["sources"]
                yield event
            yield {"type": "done"}
        except Exception as error:
            logger.exception("Chat failed")
            answer["error"] = str(error) or type(error).__name__
            yield {"type": "error", "text": answer["error"]}
        finally:
            # Also when the browser stops reading: keep what was written.
            if answer["content"] or answer.get("error"):
                chat["messages"].append(answer)

    response = StreamingResponse(
        (json.dumps(event) + "\n" for event in events()), media_type="application/x-ndjson",
    )
    set_cookie(response, key)
    return response


async def delete_chat(request):
    key, learner = get_learner(request)
    learner.chats.pop(request.path_params["chat_id"], None)
    return reply(key, {})


# ============================================================
# PRACTICE
# ============================================================
def question_view(session):
    """What the learner may see. Never the reference solution."""
    question = session.current_question
    if not question:
        return None
    # The larger cases make better examples than the empty tree.
    examples = sorted(question["test_cases"], key=lambda c: len(json.dumps(c["input"])))[-2:]
    return {
        **{k: question[k] for k in ("title", "statement", "topic", "difficulty", "rubric",
                                    "param_names", "param_types", "return_type")},
        "signature": session.signature,
        "examples": examples,
        "solved": session.solved,
    }


def require_question(learner):
    if not learner.practice.current_question:
        raise HTTPException(409, "Choose an exercise first.")


async def new_question(request):
    key, learner = get_learner(request)
    data = await read_json(request)
    if data.get("title"):
        if not find_question(data["title"]):
            raise HTTPException(404, "There is no problem with this title.")
        learner.practice.new_question(title=data["title"])
        learner.last_attempt = None
        return reply(key, question_view(learner.practice))
    if data.get("topic") not in TOPICS or data.get("difficulty") not in DIFFICULTIES:
        raise HTTPException(400, "Unknown topic or difficulty.")
    await run_in_threadpool(
        learner.practice.new_question, data["topic"], data["difficulty"], bool(data.get("ai")),
    )
    learner.last_attempt = None
    return reply(key, question_view(learner.practice))


async def submit(request):
    key, learner = get_learner(request)
    require_question(learner)
    code = str((await read_json(request)).get("code", ""))
    if not code.strip() or len(code) > MAX_CODE:
        raise HTTPException(400, "Write your solution first.")
    graded = await run_in_threadpool(learner.practice.grade, code)
    learner.last_attempt = (code, graded)
    return reply(key, graded)


async def feedback(request):
    """Separate from submit, so the verdict does not wait for the LLM."""
    key, learner = get_learner(request)
    if not learner.last_attempt:
        raise HTTPException(409, "Run your code first.")
    return reply(key, {"text": await run_in_threadpool(learner.practice.explain, *learner.last_attempt)})


async def hint(request):
    key, learner = get_learner(request)
    require_question(learner)
    return reply(key, {"text": await run_in_threadpool(learner.practice.request_hint)})


# ============================================================
# APP
# ============================================================
async def get_state(request):
    key, learner = get_learner(request)
    return reply(key, {
        "chats": [chat_view(chat) for chat in learner.chats.values()],
        "question": question_view(learner.practice),
        "topics": TOPICS,
        "difficulties": DIFFICULTIES,
        "exercises": [{k: q[k] for k in ("title", "topics", "difficulty")} for q in QUESTIONS],
    })


async def get_status(request):
    return JSONResponse(startup.status)


async def on_http_error(request, error):
    return JSONResponse({"error": error.detail}, status_code=error.status_code)


async def on_error(request, error):
    return JSONResponse({"error": str(error) or type(error).__name__}, status_code=500)


class SecurityHeaders:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        async def send_with_headers(message):
            if message["type"] == "http.response.start":
                message["headers"] = list(message["headers"]) + [
                    (name.lower().encode(), value.encode()) for name, value in SECURITY_HEADERS.items()
                ]
            await send(message)
        await self.app(scope, receive, send_with_headers if scope["type"] == "http" else send)


@asynccontextmanager
async def lifespan(app):
    startup.start()
    yield


app = Starlette(
    routes=[
        Route("/api/status", get_status),
        Route("/api/state", get_state),
        Route("/api/chat", post_chat, methods=["POST"]),
        Route("/api/chats/{chat_id}", delete_chat, methods=["DELETE"]),
        Route("/api/practice/new", new_question, methods=["POST"]),
        Route("/api/practice/submit", submit, methods=["POST"]),
        Route("/api/practice/feedback", feedback, methods=["POST"]),
        Route("/api/practice/hint", hint, methods=["POST"]),
        Mount("/", StaticFiles(directory=FRONTEND, html=True)),
    ],
    middleware=[
        # Stops other sites from reaching the app through a fake host name.
        Middleware(TrustedHostMiddleware,
                   allowed_hosts=os.getenv("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",")),
        Middleware(SecurityHeaders),
    ],
    exception_handlers={HTTPException: on_http_error, Exception: on_error},
    lifespan=lifespan,
)


if __name__ == "__main__":
    import uvicorn

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    uvicorn.run(app, host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", "8501")),
                access_log=False)
