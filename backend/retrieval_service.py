
import json
from pathlib import Path

import faiss

from backend.config import VECTOR_STORE_DIR
from backend.embedding_service import model


def search_document(document_id, question, top_k=3):
    """
    Search a document's FAISS index
    and return the most relevant text chunks.
    """

    index_path = (
        VECTOR_STORE_DIR / f"document_{document_id}.faiss"
    )

    metadata_path = (
        VECTOR_STORE_DIR / f"document_{document_id}.json"
    )

    if not index_path.exists() or not metadata_path.exists():
        raise FileNotFoundError(
            "Vector index not found. Please index the document first."
        )

    if not question.strip():
        raise ValueError("Search question cannot be empty")

    # Load FAISS index
    index = faiss.read_index(str(index_path))

    # Load chunk information
    with open(metadata_path, "r", encoding="utf-8") as file:
        metadata = json.load(file)

    if index.ntotal == 0:
        return []

    # Convert question into an embedding
    question_embedding = model.encode(
        [question],
        convert_to_numpy=True,
        normalize_embeddings=True
    )

    # Search the most similar vectors
    number_of_results = min(top_k, index.ntotal)

    scores, indices = index.search(
        question_embedding,
        number_of_results
    )

    results = []

    for score, chunk_index in zip(scores[0], indices[0]):

        if chunk_index == -1:
            continue

        chunk = metadata[int(chunk_index)]

        results.append({
            "chunk_id": chunk["chunk_id"],
            "text": chunk["text"],
            "page": chunk["page"],
            "similarity_score": round(float(score), 4)
        })

    return results
