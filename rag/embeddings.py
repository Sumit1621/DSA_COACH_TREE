import argparse

from sentence_transformers import SentenceTransformer

from rag.db import MODEL_NAME, connect
from rag.ingest import KB_ROOT, build_documents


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
# CREATE TABLE
# ============================================================

def create_table():

    connection = connect(with_vector=False)

    try:

        with connection.cursor() as cursor:

            cursor.execute(
                "CREATE EXTENSION IF NOT EXISTS vector;"
            )

            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS tree_documents (
                    id TEXT PRIMARY KEY,
                    content TEXT NOT NULL,
                    source TEXT,
                    chunk_index INTEGER,
                    embedding vector(384)
                );
                """
            )

            cursor.execute(
                """
                CREATE INDEX IF NOT EXISTS
                tree_documents_embedding_hnsw
                ON tree_documents
                USING hnsw (embedding vector_cosine_ops);
                """
            )

        connection.commit()

        print(
            "PostgreSQL pgvector table is ready."
        )

    finally:

        connection.close()


# ============================================================
# EMBEDDING
# ============================================================

def embed_texts(texts):

    model = get_model()

    vectors = model.encode(
        texts,
        show_progress_bar=True,
        convert_to_numpy=True
    )

    return vectors


# ============================================================
# BUILD PGVECTOR DATABASE
# ============================================================

def stored_documents():
    """Return {id: content} for everything already in the database."""

    connection = connect()

    try:

        return dict(
            connection.execute(
                "SELECT id, content FROM tree_documents"
            ).fetchall()
        )

    finally:

        connection.close()


def build_and_save_index(
    kb_root=KB_ROOT,
    only_if_changed=False
):

    print()
    print("=" * 70)
    print("BUILDING PGVECTOR RAG DATABASE")
    print("=" * 70)

    # --------------------------------------------------------
    # Create database table
    # --------------------------------------------------------

    create_table()

    # --------------------------------------------------------
    # Ingest documents
    # --------------------------------------------------------

    print()
    print("STEP 1: Ingesting and chunking...")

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

    if only_if_changed and stored_documents() == {
        document["id"]: document["text"]
        for document in documents
    }:

        print(
            "Knowledge base unchanged - keeping existing embeddings."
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
    # Insert into PostgreSQL
    # --------------------------------------------------------

    print()
    print(
        "STEP 3: Storing embeddings in PostgreSQL..."
    )

    connection = connect()

    try:

        with connection.cursor() as cursor:

            # Remove old RAG documents
            cursor.execute(
                "DELETE FROM tree_documents"
            )

            for document, vector in zip(
                documents,
                vectors
            ):

                cursor.execute(
                    """
                    INSERT INTO tree_documents
                    (
                        id,
                        content,
                        source,
                        chunk_index,
                        embedding
                    )
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (id)
                    DO UPDATE SET
                        content = EXCLUDED.content,
                        source = EXCLUDED.source,
                        chunk_index = EXCLUDED.chunk_index,
                        embedding = EXCLUDED.embedding;
                    """,
                    (
                        document["id"],
                        document["text"],
                        document["source"],
                        document["chunk_index"],
                        vector
                    )
                )

        connection.commit()

    finally:

        connection.close()

    print()
    print("=" * 70)
    print("PGVECTOR RAG DATABASE CREATED SUCCESSFULLY")
    print("=" * 70)

    print(
        f"Total chunks stored: {len(documents)}"
    )


# ============================================================
# RUN
# ============================================================

if __name__ == "__main__":

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--if-changed",
        action="store_true",
        help="skip the rebuild when the database already matches"
    )

    build_and_save_index(
        only_if_changed=parser.parse_args().if_changed
    )
