"""
Prepare everything the app needs, in the background, and report progress.

The page opens at once and shows what is still loading.
"""
import json
import logging
import os
import threading
import time
import urllib.request

logger = logging.getLogger(__name__)

MODEL = os.getenv("OLLAMA_MODEL", "llama3.2:latest")
RETRY_SECONDS = 5

status = {
    "notes": {"ready": False, "text": "Preparing the notes"},
    "model": {"ready": False, "text": "Looking for Ollama", "name": MODEL},
}


def _ollama_url():
    return (os.getenv("OLLAMA_BASE_URL") or "http://localhost:11434").rstrip("/")


def prepare_notes():
    from backend.rag.embeddings import build_and_save_index
    from backend.rag.retriever import get_retriever

    build_and_save_index(only_if_changed=True)
    get_retriever()
    status["notes"].update(ready=True, text="Notes ready")


def prepare_model():
    try:
        with urllib.request.urlopen(f"{_ollama_url()}/api/tags", timeout=5) as response:
            installed = {model["name"] for model in json.load(response)["models"]}
    except OSError as error:
        raise RuntimeError("Ollama is not running. Start Ollama and this will continue.") from error

    name = MODEL if ":" in MODEL else f"{MODEL}:latest"
    if name not in installed:
        status["model"]["text"] = f"Downloading {MODEL}"
        request = urllib.request.Request(
            f"{_ollama_url()}/api/pull", json.dumps({"model": MODEL}).encode(),
            {"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(request, timeout=300) as response:
            for line in response:
                event = json.loads(line)
                if event.get("error"):
                    raise RuntimeError(event["error"])
                if event.get("total"):
                    percent = 100 * event.get("completed", 0) // event["total"]
                    status["model"]["text"] = f"Downloading {MODEL}: {percent}%"
    status["model"].update(ready=True, text=f"{MODEL} ready")


def _until_done(key, step):
    while not status[key]["ready"]:
        try:
            step()
        except Exception as error:
            logger.warning("%s: %s", key, error)
            status[key]["text"] = str(error).splitlines()[0][:200]
            time.sleep(RETRY_SECONDS)


def start():
    for key, step in (("notes", prepare_notes), ("model", prepare_model)):
        threading.Thread(target=_until_done, args=(key, step), daemon=True).start()
