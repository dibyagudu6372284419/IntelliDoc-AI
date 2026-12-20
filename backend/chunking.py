
from langchain_text_splitters import RecursiveCharacterTextSplitter


def split_document(pages):
    """
    Divide extracted document text into smaller chunks.
    Preserve page numbers and chunk numbers.
    """

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=500,
        chunk_overlap=100,
        separators=["\n\n", "\n", " ", ""]
    )

    texts = []
    metadatas = []

    for page_data in pages:
        text = page_data["text"]

        if text.strip():
            texts.append(text)

            metadatas.append({
                "page": page_data["page"]
            })

    documents = splitter.create_documents(
        texts,
        metadatas=metadatas
    )

    chunks = []

    for index, document in enumerate(documents):
        chunks.append({
            "chunk_id": index + 1,
            "text": document.page_content,
            "page": document.metadata.get("page")
        })

    return chunks
