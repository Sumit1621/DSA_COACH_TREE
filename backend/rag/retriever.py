import re
import threading

import psycopg
from rank_bm25 import BM25Okapi

from backend.rag.db import MODEL_NAME, connect


def tokenize(text):
    """Lowercase words without punctuation, so "tree?" matches "tree"."""
    return re.findall(r"[a-z0-9]+", text.lower())


# ============================================================
# RETRIEVER
# ============================================================

EMPTY_DATABASE = (
    "The knowledge base has not been loaded into PostgreSQL yet. "
    "Run: python -m backend.rag.embeddings"
)


class Retriever:

    def __init__(self):

        print(
            "Loading embedding model..."
        )

        # Imported here because it pulls in PyTorch, which is slow to load.
        from sentence_transformers import SentenceTransformer

        self.model = SentenceTransformer(
            MODEL_NAME
        )

        print(
            "Loading documents from PostgreSQL..."
        )

        self.documents = self._load_documents()

        print(
            f"Loaded {len(self.documents)} documents."
        )

        if not self.documents:

            raise RuntimeError(EMPTY_DATABASE)

        # ----------------------------------------------------
        # BM25 INDEX
        # ----------------------------------------------------

        tokenized_documents = [
            tokenize(document["content"])
            for document in self.documents
        ]

        self.bm25 = BM25Okapi(
            tokenized_documents
        )

        print(
            "BM25 keyword index ready."
        )


    # ========================================================
    # LOAD DOCUMENTS
    # ========================================================

    def _load_documents(self):

        connection = connect()

        try:

            with connection.cursor() as cursor:

                cursor.execute(
                    """
                    SELECT
                        id,
                        content,
                        source,
                        chunk_index
                    FROM documents
                    ORDER BY id;
                    """
                )

                rows = cursor.fetchall()

        except psycopg.errors.UndefinedTable:

            raise RuntimeError(EMPTY_DATABASE) from None

        finally:

            connection.close()


        documents = []

        for row in rows:

            documents.append(
                {
                    "id": row[0],
                    "content": row[1],
                    "source": row[2],
                    "chunk_index": row[3]
                }
            )

        return documents


    # ========================================================
    # EMBEDDING SEARCH
    # ========================================================

    def semantic_search(
        self,
        query,
        top_k=5
    ):

        query_vector = self.model.encode(
            query,
            convert_to_numpy=True
        )

        connection = connect()

        try:

            with connection.cursor() as cursor:

                cursor.execute(
                    """
                    SELECT
                        id,
                        content,
                        source,
                        chunk_index,
                        1 - (embedding <=> %s)
                            AS similarity
                    FROM documents
                    ORDER BY embedding <=> %s
                    LIMIT %s;
                    """,
                    (
                        query_vector,
                        query_vector,
                        top_k
                    )
                )

                rows = cursor.fetchall()

        finally:

            connection.close()


        results = []

        for row in rows:

            results.append(
                {
                    "id": row[0],
                    "text": row[1],
                    "source": row[2],
                    "chunk_index": row[3],
                    "score": float(row[4]),
                    "retrieval_type": "semantic"
                }
            )

        return results


    # ========================================================
    # BM25 SEARCH
    # ========================================================

    def keyword_search(
        self,
        query,
        top_k=5
    ):

        tokenized_query = tokenize(query)

        scores = self.bm25.get_scores(
            tokenized_query
        )

        ranked_indices = sorted(
            range(len(scores)),
            key=lambda i: scores[i],
            reverse=True
        )

        results = []

        for index in ranked_indices[:top_k]:

            # No query word appears in this document (or any after it).
            if scores[index] <= 0:
                break

            document = self.documents[index]

            results.append(
                {
                    "id": document["id"],
                    "text": document["content"],
                    "source": document["source"],
                    "chunk_index": document["chunk_index"],
                    "score": float(scores[index]),
                    "retrieval_type": "keyword"
                }
            )

        return results


    # ========================================================
    # HYBRID SEARCH
    # ========================================================

    def hybrid_search(
        self,
        query,
        top_k=5,
        alpha=0.5
    ):
        semantic_results = self.semantic_search(
            query,
            top_k=top_k
        )

        keyword_results = self.keyword_search(
            query,
            top_k=top_k
        )
        # ----------------------------------------------------
        # Normalize semantic scores
        # ----------------------------------------------------

        semantic_scores = {}

        for result in semantic_results:

            semantic_scores[
                result["id"]
            ] = result["score"]


        # ----------------------------------------------------
        # Normalize BM25 scores
        # ----------------------------------------------------

        keyword_scores = {}

        for result in keyword_results:

            keyword_scores[
                result["id"]
            ] = result["score"]


        max_keyword = max(
            keyword_scores.values(),
            default=1
        )

        if max_keyword == 0:
            max_keyword = 1


        # ----------------------------------------------------
        # Combine scores
        # ----------------------------------------------------

        combined = {}

        all_ids = set(
            semantic_scores
        ) | set(
            keyword_scores
        )

        for document_id in all_ids:

            semantic_score = semantic_scores.get(
                document_id,
                0
            )

            keyword_score = (
                keyword_scores.get(
                    document_id,
                    0
                ) / max_keyword
            )

            final_score = (
                alpha * semantic_score
                +
                (1 - alpha) * keyword_score
            )

            combined[
                document_id
            ] = final_score


        # ----------------------------------------------------
        # Get document information
        # ----------------------------------------------------

        # Use the rows returned by the searches: the database may have
        # been rebuilt since self.documents was loaded.
        document_map = {
            result["id"]: result
            for result in keyword_results + semantic_results
        }

        ranked_ids = sorted(
            combined,
            key=combined.get,
            reverse=True
        )

        results = []

        for document_id in ranked_ids[:top_k]:

            document = document_map[
                document_id
            ]

            results.append(
                {
                    "id": document["id"],
                    "text": document["text"],
                    "source": document["source"],
                    "chunk_index": document["chunk_index"],
                    "score": combined[
                        document_id
                    ]
                }
            )

        return results


# ============================================================
# SHARED INSTANCE
# ============================================================

_retriever = None
_retriever_lock = threading.Lock()


def get_retriever():
    """
    Create the retriever on first use. A failure (database still
    starting, not built yet) is not cached, so the next call retries.
    """

    global _retriever

    with _retriever_lock:

        if _retriever is None:
            _retriever = Retriever()

        return _retriever


# ============================================================
# TEST RETRIEVER
# ============================================================

if __name__ == "__main__":

    retriever = Retriever()

    query = input(
        "\nAsk a question: "
    )

    print(
        "\nSearching..."
    )

    results = retriever.hybrid_search(
        query,
        top_k=5,
        alpha=0.5
    )

    print(
        "\n" + "=" * 70
    )

    for i, result in enumerate(
        results,
        start=1
    ):

        print(
            f"\nRESULT {i}"
        )

        print(
            "Source:",
            result["source"]
        )

        print(
            "Chunk:",
            result["chunk_index"]
        )

        print(
            "Score:",
            result["score"]
        )

        print(
            "Content:"
        )

        print(
            result["text"][:500]
        )