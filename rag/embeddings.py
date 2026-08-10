import os
import json

import faiss
import numpy as np

from sentence_transformers import SentenceTransformer

from rag.ingest import build_documents


# ============================================================
# CONFIGURATION
# ============================================================

MODEL_NAME = "all-MiniLM-L6-v2"

INDEX_DIR = os.path.join(
    "rag",
    "faiss_store"
)

INDEX_FILE = os.path.join(
    INDEX_DIR,
    "index.faiss"
)

CHUNKS_FILE = os.path.join(
    INDEX_DIR,
    "chunks.json"
)


# ============================================================
# EMBEDDING MODEL
# ============================================================

_model = None


def get_model():

    global _model

    if _model is None:

        print(
            f"Loading embedding model: {MODEL_NAME}"
        )

        _model = SentenceTransformer(
            MODEL_NAME
        )

    return _model


# ============================================================
# CREATE EMBEDDINGS
# ============================================================

def embed_texts(texts):

    model = get_model()

    vectors = model.encode(
        texts,
        show_progress_bar=True,
        convert_to_numpy=True
    )

    return vectors.astype(
        "float32"
    )


# ============================================================
# BUILD FAISS INDEX
# ============================================================

def build_and_save_index(
    kb_root="knowledge_base"
):

    os.makedirs(
        INDEX_DIR,
        exist_ok=True
    )

    print()
    print(
        "STEP 1: Ingesting and chunking..."
    )

    documents = build_documents(
        kb_root
    )

    print(
        f"Chunks created: {len(documents)}"
    )

    if not documents:

        print(
            "No documents found."
        )

        return

    # --------------------------------------------------------
    # Generate embeddings
    # --------------------------------------------------------

    print()
    print(
        "STEP 2: Generating embeddings..."
    )

    texts = [
        document["text"]
        for document in documents
    ]

    vectors = embed_texts(
        texts
    )

    print(
        "Embedding shape:",
        vectors.shape
    )

    # --------------------------------------------------------
    # Normalize vectors
    # --------------------------------------------------------

    faiss.normalize_L2(
        vectors
    )

    # --------------------------------------------------------
    # Create FAISS index
    # Inner Product on normalized vectors
    # is equivalent to cosine similarity
    # --------------------------------------------------------

    dimension = vectors.shape[1]

    index = faiss.IndexFlatIP(
        dimension
    )

    index.add(
        vectors
    )

    # --------------------------------------------------------
    # Save FAISS index
    # --------------------------------------------------------

    print()
    print(
        "STEP 3: Saving FAISS index..."
    )

    faiss.write_index(
        index,
        INDEX_FILE
    )

    # --------------------------------------------------------
    # Save chunks + metadata
    # --------------------------------------------------------

    with open(
        CHUNKS_FILE,
        "w",
        encoding="utf-8"
    ) as f:

        json.dump(
            documents,
            f,
            indent=2,
            ensure_ascii=False
        )

    print()
    print(
        "RAG index successfully created!"
    )

    print(
        f"FAISS index: {INDEX_FILE}"
    )

    print(
        f"Chunks metadata: {CHUNKS_FILE}"
    )


# ============================================================
# LOAD EXISTING FAISS INDEX
# ============================================================

def load_index():

    if not os.path.exists(
        INDEX_FILE
    ):

        raise FileNotFoundError(
            "FAISS index not found. "
            "Run: python -m rag.embeddings"
        )

    if not os.path.exists(
        CHUNKS_FILE
    ):

        raise FileNotFoundError(
            "Chunk metadata not found."
        )

    index = faiss.read_index(
        INDEX_FILE
    )

    with open(
        CHUNKS_FILE,
        "r",
        encoding="utf-8"
    ) as f:

        documents = json.load(f)

    return index, documents


# ============================================================
# RUN
# ============================================================

if __name__ == "__main__":

    build_and_save_index()

