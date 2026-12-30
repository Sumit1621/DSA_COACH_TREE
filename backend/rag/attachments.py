"""Turn files attached in the chat into a short context for the question."""
import os
import tempfile

from rank_bm25 import BM25Okapi

from backend.rag.ingest import chunk_text, load_file
from backend.rag.retriever import tokenize


def relevant_excerpts(files, query, max_chunks=4):
    """
    files: list of (name, bytes). Returns the chunks that best match the
    query, or "" if nothing could be read.
    """
    chunks = []
    for name, data in files:
        with tempfile.TemporaryDirectory() as folder:
            # Only the extension is used, never the user-supplied path.
            path = os.path.join(folder, "upload" + os.path.splitext(name)[1])
            with open(path, "wb") as f:
                f.write(data)
            text = load_file(path)
        chunks += [(name, chunk) for chunk in chunk_text(text)]

    if len(chunks) > max_chunks:
        scores = BM25Okapi([tokenize(c) for _, c in chunks]).get_scores(tokenize(query))
        best = sorted(range(len(chunks)), key=lambda i: scores[i], reverse=True)
        chunks = [chunks[i] for i in sorted(best[:max_chunks])]

    return "\n\n".join(f"[{name}]\n{chunk}" for name, chunk in chunks)
