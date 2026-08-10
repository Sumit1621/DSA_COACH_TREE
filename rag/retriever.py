import re
import math

from collections import Counter

import numpy as np

from rag.embeddings import (
    load_index,
    embed_texts
)


# ============================================================
# TOKENIZER
# ============================================================

def _tokenize(text):

    return re.findall(
        r"[a-zA-Z0-9_]+",
        text.lower()
    )


# ============================================================
# BM25 KEYWORD RETRIEVER
# ============================================================

class SimpleBM25:

    def __init__(
        self,
        documents,
        k1=1.5,
        b=0.75
    ):

        self.k1 = k1
        self.b = b

        self.tokenized_docs = [
            _tokenize(doc)
            for doc in documents
        ]

        self.doc_lengths = [
            len(doc)
            for doc in self.tokenized_docs
        ]

        self.doc_count = len(
            documents
        )

        if self.doc_count == 0:

            raise ValueError(
                "No documents available."
            )

        self.avg_doc_length = (
            sum(self.doc_lengths)
            / self.doc_count
        )

        # ----------------------------------------------------
        # Document frequency
        # ----------------------------------------------------

        df = Counter()

        for tokens in self.tokenized_docs:

            for word in set(tokens):

                df[word] += 1

        self.idf = {

            word:
            math.log(
                1
                +
                (
                    self.doc_count
                    - frequency
                    + 0.5
                )
                /
                (
                    frequency
                    + 0.5
                )
            )

            for word, frequency
            in df.items()
        }

        # ----------------------------------------------------
        # Term frequencies
        # ----------------------------------------------------

        self.term_freqs = [

            Counter(tokens)

            for tokens
            in self.tokenized_docs

        ]

    def score(self, query):

        query_tokens = _tokenize(
            query
        )

        scores = np.zeros(
            self.doc_count
        )

        for i in range(
            self.doc_count
        ):

            doc_length = (
                self.doc_lengths[i]
            )

            term_frequency = (
                self.term_freqs[i]
            )

            score = 0.0

            for word in query_tokens:

                if word not in term_frequency:
                    continue

                frequency = (
                    term_frequency[word]
                )

                idf = self.idf.get(
                    word,
                    0
                )

                numerator = (
                    frequency
                    * (self.k1 + 1)
                )

                denominator = (

                    frequency

                    +
                    self.k1
                    *
                    (
                        1
                        -
                        self.b
                        +
                        self.b
                        *
                        doc_length
                        /
                        self.avg_doc_length
                    )
                )

                score += (
                    idf
                    *
                    numerator
                    /
                    denominator
                )

            scores[i] = score

        return scores


# ============================================================
# RETRIEVER
# ============================================================

class Retriever:

    def __init__(self):

        print(
            "Loading FAISS index..."
        )

        self.index, self.documents = (
            load_index()
        )

        self.texts = [

            document["text"]

            for document
            in self.documents

        ]

        print(
            "Building BM25 keyword index..."
        )

        self.bm25 = SimpleBM25(
            self.texts
        )

        print(
            f"Retriever ready with "
            f"{len(self.documents)} chunks."
        )

    # ========================================================
    # EMBEDDING SEARCH
    # ========================================================

    def embedding_search(
        self,
        query,
        top_k=5
    ):

        query_vector = embed_texts(
            [query]
        )

        # Normalize for cosine similarity
        import faiss

        faiss.normalize_L2(
            query_vector
        )

        scores, indices = (
            self.index.search(
                query_vector,
                top_k
            )
        )

        results = []

        for score, index in zip(
            scores[0],
            indices[0]
        ):

            if index == -1:
                continue

            results.append({

                **self.documents[index],

                "score":
                    float(score)

            })

        return results

    # ========================================================
    # KEYWORD SEARCH
    # ========================================================

    def keyword_search(
        self,
        query,
        top_k=5
    ):

        scores = self.bm25.score(
            query
        )

        top_indices = np.argsort(
            scores
        )[::-1][:top_k]

        results = []

        for index in top_indices:

            if scores[index] <= 0:
                continue

            results.append({

                **self.documents[index],

                "score":
                    float(scores[index])

            })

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

        # ----------------------------------------------------
        # Embedding scores
        # ----------------------------------------------------

        query_vector = embed_texts(
            [query]
        )

        import faiss

        faiss.normalize_L2(
            query_vector
        )

        embedding_scores, _ = (
            self.index.search(
                query_vector,
                len(self.documents)
            )
        )

        embedding_scores = (
            embedding_scores[0]
        )

        # ----------------------------------------------------
        # Keyword scores
        # ----------------------------------------------------

        keyword_scores = (
            self.bm25.score(query)
        )

        # ----------------------------------------------------
        # Normalize
        # ----------------------------------------------------

        def normalize(scores):

            scores = np.array(
                scores,
                dtype=float
            )

            minimum = scores.min()
            maximum = scores.max()

            if maximum - minimum < 1e-10:

                return np.zeros_like(
                    scores
                )

            return (
                scores - minimum
            ) / (
                maximum - minimum
            )

        embedding_scores = normalize(
            embedding_scores
        )

        keyword_scores = normalize(
            keyword_scores
        )

        # ----------------------------------------------------
        # Combine
        # ----------------------------------------------------

        combined_scores = (

            alpha
            * embedding_scores

            +

            (1 - alpha)
            * keyword_scores

        )

        top_indices = np.argsort(
            combined_scores
        )[::-1][:top_k]

        results = []

        for index in top_indices:

            results.append({

                **self.documents[index],

                "score":
                    float(
                        combined_scores[index]
                    )

            })

        return results


# ============================================================
# MANUAL TEST
# ============================================================

if __name__ == "__main__":

    import sys

    query = (
        " ".join(sys.argv[1:])
        or
        "How does BST deletion work?"
    )

    retriever = Retriever()

    print()
    print("=" * 70)
    print("EMBEDDING SEARCH")
    print("=" * 70)

    results = retriever.embedding_search(
        query,
        top_k=3
    )

    for result in results:

        print(
            f"[{result['score']:.3f}] "
            f"{result['source']}"
        )

        print(
            result["text"][:200]
        )

        print()

    print()
    print("=" * 70)
    print("KEYWORD SEARCH")
    print("=" * 70)

    results = retriever.keyword_search(
        query,
        top_k=3
    )

    for result in results:

        print(
            f"[{result['score']:.3f}] "
            f"{result['source']}"
        )

        print(
            result["text"][:200]
        )

        print()

    print()
    print("=" * 70)
    print("HYBRID SEARCH")
    print("=" * 70)

    results = retriever.hybrid_search(
        query,
        top_k=3
    )

    for result in results:

        print(
            f"[{result['score']:.3f}] "
            f"{result['source']}"
        )

        print(
            result["text"][:200]
        )

        print()

