
import json
from pathlib import Path

import faiss
import numpy as np

from backend.config import VECTOR_STORE_DIR


def save_vector_store(document_id, chunks, embeddings):
    """
    Save document embeddings in FAISS
    and save chunk information in JSON.
    """

    embeddings = np.asarray(
        embeddings,
        dtype=np.float32
    )

    if len(chunks) != len(embeddings):
        raise ValueError(
            "Number of chunks and embeddings must match"
        )

    if len(embeddings) == 0:
        raise ValueError("No embeddings provided")

    # Create FAISS index
    dimension = embeddings.shape[1]

    index = faiss.IndexFlatIP(dimension)

    # Add embeddings to the index
    index.add(embeddings)

    # Create file paths
    index_path = (
        VECTOR_STORE_DIR / f"document_{document_id}.faiss"
    )

    metadata_path = (
        VECTOR_STORE_DIR / f"document_{document_id}.json"
    )

    # Save FAISS index
    faiss.write_index(index, str(index_path))

    # Save chunk metadata
    metadata = [
        {
            "chunk_id": chunk["chunk_id"],
            "text": chunk["text"],
            "page": chunk["page"]
        }
        for chunk in chunks
    ]

    with open(metadata_path, "w", encoding="utf-8") as file:
        json.dump(metadata, file, ensure_ascii=False, indent=4)

    return {
        "total_vectors": index.ntotal,
        "vector_dimensions": dimension,
        "index_path": str(index_path),
        "metadata_path": str(metadata_path)
    }
