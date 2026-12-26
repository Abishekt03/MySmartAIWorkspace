import os
import io
import hashlib

import chromadb
from dotenv import load_dotenv
from google import genai
from pypdf import PdfReader

load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

EMBEDDING_MODEL = os.getenv(
    "GEMINI_EMBEDDING_MODEL",
    "gemini-embedding-001"
)

chroma = chromadb.PersistentClient(path="./chroma_data")

collection = chroma.get_or_create_collection(
    name="company_policies"
)


def extract_text(filename: str, file_bytes: bytes) -> str:
    extension = os.path.splitext(filename)[1].lower()

    if extension == ".txt":
        return file_bytes.decode("utf-8-sig")

    if extension == ".pdf":
        reader = PdfReader(io.BytesIO(file_bytes))
        return "\n".join(page.extract_text() or "" for page in reader.pages)

    raise ValueError("Only PDF and TXT files are supported.")


def split_text(text: str, chunk_size: int = 1000, overlap: int = 150):
    text = " ".join(text.split())

    if not text:
        return []

    chunks = []
    step = chunk_size - overlap

    for start in range(0, len(text), step):
        chunk = text[start:start + chunk_size]

        if chunk:
            chunks.append(chunk)

        if start + chunk_size >= len(text):
            break

    return chunks


def ingest_document(
    filename: str,
    file_bytes: bytes,
    document_id: str | None = None
):
    text = extract_text(filename, file_bytes)
    chunks = split_text(text)

    if not chunks:
        raise ValueError("No readable text found in the document.")

    # Stable ID based on filename
    if document_id is None:
        document_id = hashlib.sha256(
            filename.encode("utf-8")
        ).hexdigest()[:16]

    # Generate embeddings for the chunks
    response = client.models.embed_content(
        model=EMBEDDING_MODEL,
        contents=chunks
    )

    embeddings = [item.values for item in response.embeddings]

    # Remove previous chunks for this document
    collection.delete(where={"document_id": document_id})

    ids = [f"{document_id}_{index}" for index in range(len(chunks))]

    metadata = [
        {
            "document_id": document_id,
            "filename": filename,
            "chunk_index": index
        }
        for index in range(len(chunks))
    ]

    collection.upsert(
        ids=ids,
        documents=chunks,
        embeddings=embeddings,
        metadatas=metadata
    )

    return {
        "filename": filename,
        "chunks_stored": len(chunks),
        "message": "Document indexed successfully."
    }

def delete_document(document_id: str):
    # Find chunks belonging to the document
    results = collection.get(
        where={"document_id": document_id}
    )

    if not results["ids"]:
        raise ValueError("Document not found.")

    # Delete all chunks for the document
    collection.delete(
        where={"document_id": document_id}
    )

    return {
        "message": "Document deleted successfully.",
        "document_id": document_id
    }
