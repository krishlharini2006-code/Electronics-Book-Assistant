
import json
import os
import faiss
import numpy as np
from fastembed import TextEmbedding

# Project paths
CHUNKS_FILE = "storage/chunks.jsonl"
INDEX_FILE = "storage/faiss.index"
METADATA_FILE = "storage/vector_metadata.json"

print("Loading textbook chunks...")

chunks = []
with open(CHUNKS_FILE, "r", encoding="utf-8") as f:
    for line in f:
        chunks.append(json.loads(line))

print(f"Loaded {len(chunks)} chunks")

# Load BGE embedding model
print("Loading BGE-small embedding model...")

model = TextEmbedding(
    model_name="BAAI/bge-small-en-v1.5"
)

# Generate embeddings
texts = [
    "passage: " + chunk["text"]
    for chunk in chunks
]

print("Generating embeddings...")

print("Generating embeddings in small batches...")

all_embeddings = []

for i in range(0, len(texts), 4):
    batch = texts[i:i+4]

    batch_embeddings = list(
        model.embed(batch, batch_size=1)
    )

    all_embeddings.extend(batch_embeddings)

    print(f"Processed {min(i+4, len(texts))}/{len(texts)} chunks")

embeddings = np.array(all_embeddings, dtype="float32")

# Normalize embeddings
faiss.normalize_L2(embeddings)

# Create FAISS index
dimension = embeddings.shape[1]

index = faiss.IndexFlatIP(dimension)
index.add(embeddings)

# Save index and metadata
faiss.write_index(index, INDEX_FILE)

with open(METADATA_FILE, "w", encoding="utf-8") as f:
    json.dump(chunks, f, ensure_ascii=False, indent=2)

print("\nVector indexing completed!")
print("Total vectors:", index.ntotal)
print("Embedding dimensions:", dimension)
print("Index saved:", INDEX_FILE)
print("Metadata saved:", METADATA_FILE)
