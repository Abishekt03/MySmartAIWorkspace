import os
import io
import hashlib

import chromadb
from dotenv import load_dotenv
from google import genai
from pypdf import PdfReader
from google.cloud import storage
load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

EMBEDDING_MODEL = os.getenv(
    "GEMINI_EMBEDDING_MODEL",
    "gemini-embedding-001"
)

CHROMA_PATH = os.getenv("CHROMA_PATH", "./chroma_data")
GCS_BUCKET_NAME = os.getenv("GCS_BUCKET_NAME")

def upload_to_gcs(filename: str, file_bytes: bytes, document_id: str):
    if not GCS_BUCKET_NAME:
        raise ValueError("GCS_BUCKET_NAME is not configured.")

    storage_client = storage.Client()
    bucket = storage_client.bucket(GCS_BUCKET_NAME)

    blob = bucket.blob(f"documents/{document_id}/{filename}")
    blob.upload_from_string(file_bytes)

    return blob.name

chroma = chromadb.PersistentClient(
    path=CHROMA_PATH
)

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


def split_text(text: str, chunk_size: int = 800, overlap: int = 100):

    # Preserve paragraph boundaries
    paragraphs = [
        paragraph.strip()
        for paragraph in text.split("\n")
        if paragraph.strip()
    ]

    chunks = []
    current_chunk = ""

    for paragraph in paragraphs:

        # Handle paragraphs larger than the chunk size
        if len(paragraph) > chunk_size:

            if current_chunk:
                chunks.append(current_chunk.strip())
                current_chunk = ""

            step = chunk_size - overlap

            for start in range(0, len(paragraph), step):
                piece = paragraph[start:start + chunk_size]

                if piece:
                    chunks.append(piece)

                if start + chunk_size >= len(paragraph):
                    break

            continue

        # Add paragraph if it fits
        if len(current_chunk) + len(paragraph) + 1 <= chunk_size:

            current_chunk += (
                "\n" + paragraph if current_chunk else paragraph
            )

        else:
            # Store completed chunk
            chunks.append(current_chunk.strip())

            # Start next chunk with overlap
            previous_text = current_chunk[-overlap:]

            current_chunk = previous_text + "\n" + paragraph

            # Prevent overlap from exceeding the chunk size
            if len(current_chunk) > chunk_size:
                current_chunk = paragraph

    if current_chunk:
        chunks.append(current_chunk.strip())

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
    # Generate unique IDs for the new version
    import uuid

    version = uuid.uuid4().hex[:8]

    ids = [
        f"{document_id}_{version}_{index}"
        for index in range(len(chunks))
    ]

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
    # Remove old chunks only after new chunks are stored
    # Find previous chunks belonging to this document
    old_ids = [
        old_id
        for old_id in collection.get(
            where={"document_id": document_id}
        )["ids"]
        if old_id not in ids
    ]

    # Delete only when previous chunks exist
    if old_ids:
        collection.delete(ids=old_ids)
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
