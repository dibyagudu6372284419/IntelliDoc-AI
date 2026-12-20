
from sentence_transformers import SentenceTransformer


# Load the pre-trained embedding model
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

print("Loading Sentence Transformer model...")

model = SentenceTransformer(MODEL_NAME)

print("Embedding model loaded successfully!")


def generate_embeddings(chunks):
    """
    Convert document chunks into numerical vectors.
    """

    texts = [
        chunk["text"]
        for chunk in chunks
    ]

    embeddings = model.encode(
        texts,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=True
    )

    return embeddings
