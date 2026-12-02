
import sys
from pathlib import Path

import numpy as np
import faiss

sys.path.append(str(Path(__file__).parent.parent / "src"))

from hybrid_search import hybrid_search, model, index, chunks


# Same questions for both retrieval methods
questions = [
    {"question": "What is Ohm's law?", "pages": [78, 79]},
    {"question": "What is electrical resistance?", "pages": [47, 49, 51]},
    {"question": "Explain series circuits", "pages": [83, 84, 86, 87, 88]},
    {"question": "Explain Kirchhoff's Current Law", "pages": [115, 116]},
    {"question": "What is a semiconductor?", "pages": [14, 15, 22]},
    {"question": "Explain intrinsic semiconductors", "pages": [21, 22, 23]},
    {"question": "What is a PN junction diode?", "pages": [30, 31, 32]},
    {"question": "Explain forward bias", "pages": [31]},
        {
        "question": "What is conductance?",
        "pages": [47, 48, 49]
    },
    {
        "question": "Explain nodal analysis",
        "pages": [215, 216, 217]
    },
]


def vector_only_search(query, top_k=5):
    embedding = np.array(
        list(model.query_embed("query: " + query)),
        dtype="float32"
    )

    faiss.normalize_L2(embedding)

    scores, indices = index.search(embedding, top_k)

    return [
        chunks[int(i)]
        for i in indices[0]
        if i >= 0
    ]


baseline_hits = 0
improved_hits = 0

print("\nBASELINE VS IMPROVED RETRIEVAL")
print("=" * 55)

for item in questions:
    query = item["question"]
    expected_pages = item["pages"]

    baseline = vector_only_search(query, top_k=5)
    improved = hybrid_search(query, top_k=5)

    baseline_hit = any(
        chunk["page"] in expected_pages
        for chunk in baseline
    )

    improved_hit = any(
        chunk["page"] in expected_pages
        for score, chunk in improved
    )

    baseline_hits += int(baseline_hit)
    improved_hits += int(improved_hit)

    print(f"\nQuestion: {query}")
    print("Vector-only:", "HIT" if baseline_hit else "MISS")
    print("Hybrid + Reranking:", "HIT" if improved_hit else "MISS")


total = len(questions)

print("\n" + "=" * 55)
print("FINAL EVALUATION RESULTS")
print("=" * 55)

print("Total questions:", total)

print(
    "Vector-only hits:",
    baseline_hits,
    "/",
    total
)

print(
    "Vector-only hit rate:",
    round(baseline_hits / total * 100, 2),
    "%"
)

print(
    "Improved hits:",
    improved_hits,
    "/",
    total
)

print(
    "Improved hit rate:",
    round(improved_hits / total * 100, 2),
    "%"
)
