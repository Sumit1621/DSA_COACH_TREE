from backend.rag.attachments import relevant_excerpts
from backend.rag.ingest import build_documents, chunk_text
from backend.rag.retriever import tokenize


def test_no_chunk_is_only_overlap():
    assert len(chunk_text(" ".join(map(str, range(200))))) == 1
    assert chunk_text(" ".join(map(str, range(201))))[-1].endswith("200")


def test_tokenize_ignores_punctuation():
    assert tokenize("What is a B-Tree?") == ["what", "is", "a", "b", "tree"]


def test_knowledge_base_is_readable_from_anywhere(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    docs = build_documents()
    assert len({d["source"] for d in docs}) == 13
    assert len({d["id"] for d in docs}) == len(docs)
    assert not any("\\" in d["id"] or "\0" in d["text"] for d in docs)


def test_attachments_return_the_matching_part():
    text = " ".join(["filler"] * 2000 + ["splay", "rotation"] + ["filler"] * 500)
    out = relevant_excerpts([("notes.txt", text.encode())], "Explain splay?")
    assert "splay" in out and len(out) < len(text)
    assert relevant_excerpts([], "x") == ""
