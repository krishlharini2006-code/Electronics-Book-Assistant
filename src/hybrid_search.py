
import json
import faiss
import numpy as np
from fastembed import TextEmbedding
from fastembed.rerank.cross_encoder import TextCrossEncoder
from rank_bm25 import BM25Okapi

# Load chunks and vector index
with open("storage/vector_metadata.json", "r", encoding="utf-8") as f:
    chunks = json.load(f)

index = faiss.read_index("storage/faiss.index")

# Load models
model = TextEmbedding(model_name="BAAI/bge-small-en-v1.5")
reranker = TextCrossEncoder(
    model_name="Xenova/ms-marco-MiniLM-L-6-v2"
)

# Build BM25 index
tokenized_corpus = [
    chunk["text"].lower().split() for chunk in chunks
]
bm25 = BM25Okapi(tokenized_corpus)


def hybrid_search(query, top_k=5):
    candidate_k = 15

    # Vector search
    query_embedding = np.array(
        list(model.query_embed("query: " + query)),
        dtype="float32"
    )
    faiss.normalize_L2(query_embedding)

    vector_scores, vector_indices = index.search(
        query_embedding, candidate_k
    )

    vector_ranks = {
        int(idx): rank
        for rank, idx in enumerate(vector_indices[0], start=1)
        if idx >= 0
    }

    # BM25 search
    keyword_scores = bm25.get_scores(query.lower().split())
    keyword_indices = np.argsort(keyword_scores)[::-1][:candidate_k]

    keyword_ranks = {
        int(idx): rank
        for rank, idx in enumerate(keyword_indices, start=1)
    }

    # Combine candidates using Reciprocal Rank Fusion
    candidates = set(vector_ranks) | set(keyword_ranks)

    rrf_scores = {}
    for idx in candidates:
        score = 0.0
        if idx in vector_ranks:
            score += 1 / (60 + vector_ranks[idx])
        if idx in keyword_ranks:
            score += 1 / (60 + keyword_ranks[idx])
        rrf_scores[idx] = score

    top_candidates = sorted(
        rrf_scores,
        key=rrf_scores.get,
        reverse=True
    )[:candidate_k]

    # Rerank the top 15 candidates
    documents = [chunks[idx]["text"] for idx in top_candidates]
    rerank_scores = list(reranker.rerank(query, documents))

    reranked = sorted(
        zip(rerank_scores, top_candidates),
        key=lambda item: float(item[0]),
        reverse=True
    )

    return [
        (float(score), chunks[idx])
        for score, idx in reranked[:top_k]
    ]


if __name__ == "__main__":
    query = input("Ask an electronics question: ")

    for score, chunk in hybrid_search(query):
        print("\n" + "=" * 60)
        print("Rerank score:", round(score, 4))
        print("Book:", chunk["document"])
        print("Section:", chunk["section"])
        print("PDF Page:", chunk["page"])
        print("Content:", chunk["text"][:700])
