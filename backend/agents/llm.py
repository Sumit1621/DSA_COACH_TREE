"""One place to configure the Ollama chat model."""
import os

from dotenv import load_dotenv
from langchain_ollama import ChatOllama

load_dotenv()


def make_llm(temperature=0, **kwargs):
    return ChatOllama(
        model=os.getenv("OLLAMA_MODEL", "llama3.2:latest"),
        base_url=os.getenv("OLLAMA_BASE_URL") or None,
        temperature=temperature,
        # Ollama's small default context silently cuts off retrieved chunks.
        num_ctx=int(os.getenv("OLLAMA_NUM_CTX", "8192")),
        **kwargs,
    )
