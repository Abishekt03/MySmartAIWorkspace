
import logging
import os
from fastapi import File, UploadFile
from server.ingest_documents import ingest_document
from server.ingest_documents import upload_to_gcs
import hashlib
from server.ingest_documents import collection
from server.ingest_documents import delete_document

from fastapi import FastAPI, HTTPException, Depends
from server.auth_service import verify_firebase_token
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from server.rag_service import generate_rag_answer

logger = logging.getLogger(__name__)
    
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "https://mysmartaiworkspace.web.app",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=[
        "Content-Type",
        "Authorization",
    ],
)

def require_document_writes():
    enabled = os.getenv(
        "ENABLE_DOCUMENT_WRITES", "false"
    ).lower() == "true"

    if not enabled:
        raise HTTPException(
            status_code=403,
            detail="Document modifications are disabled."
        )
class QuestionRequest(BaseModel):
    question: str


@app.get("/")
def home():
    return {"message": "Welcome to MySmartAIWorkspace API!"}


@app.post("/ask")
def ask_question(
    request: QuestionRequest,
    user=Depends(verify_firebase_token)
):

    try:
        result = generate_rag_answer(request.question)

        return {
            "question": request.question,
            "answer": result["answer"],
            "sources": result["sources"]
        }

    except Exception:
        logger.exception("RAG request failed")

    raise HTTPException(
        status_code=500,
        detail="Unable to generate AI response."
    )
@app.post(
    "/upload",
    dependencies=[
        Depends(verify_firebase_token),
        Depends(require_document_writes)
    ]
)
async def upload_document(
    file: UploadFile = File(...),
    user=Depends(verify_firebase_token)
):
    try:
        if not file.filename:
            raise HTTPException(
                status_code=400,
                detail="Filename is required."
            )

        if not file.filename.lower().endswith((".pdf", ".txt")):
            raise HTTPException(
                status_code=400,
                detail="Only PDF and TXT files are supported."
            )

        # Read uploaded file
        file_bytes = await file.read()

        # Limit uploads to 10 MB
        if len(file_bytes) > 10 * 1024 * 1024:
            raise HTTPException(
                status_code=413,
                detail="File exceeds the 10 MB limit."
            )

        # Generate the same document ID used by ChromaDB
        document_id = hashlib.sha256(
            file.filename.encode("utf-8")
        ).hexdigest()[:16]

        # Store original document in GCS
        gcs_path = upload_to_gcs(
            filename=file.filename,
            file_bytes=file_bytes,
            document_id=document_id
        )

        # Extract, embed and store in ChromaDB
        result = ingest_document(
            filename=file.filename,
            file_bytes=file_bytes,
            document_id=document_id
        )

        result["gcs_path"] = gcs_path

        return result

    except HTTPException:
        raise

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        logger.exception("Document ingestion failed")
        raise HTTPException(
            status_code=500,
            detail="Unable to process document."
        )

    finally:
        await file.close()

@app.get("/documents")
def get_documents(
    user=Depends(verify_firebase_token)
):
    try:
        results = collection.get(
            include=["metadatas"]
        )

        documents = {}

        for metadata in results["metadatas"]:
            if not metadata:
                continue

            document_id = metadata.get("document_id")

            if document_id:
                documents[document_id] = {
                    "document_id": document_id,
                    "filename": metadata.get("filename")
                }

        return {
            "documents": list(documents.values())
        }

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to retrieve documents."
        )
@app.delete(
    "/documents/{document_id}",
    dependencies=[
        Depends(verify_firebase_token),
        Depends(require_document_writes)
    ]
)
def remove_document(
    document_id: str,
    user=Depends(verify_firebase_token)
):
    try:
        return delete_document(document_id)

    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to delete document."
        )

@app.put(
    "/documents/{document_id}",
    dependencies=[
        Depends(verify_firebase_token),
        Depends(require_document_writes)
    ]
)
async def update_document(
    document_id: str,
    file: UploadFile = File(...),
    user=Depends(verify_firebase_token)
):

    try:
        existing = collection.get(
            where={"document_id": document_id}
        )

        if not existing["ids"]:
            raise HTTPException(
                status_code=404,
                detail="Document not found."
            )

        if not file.filename:
            raise HTTPException(
                status_code=400,
                detail="Filename is required."
            )

        if not file.filename.lower().endswith((".pdf", ".txt")):
            raise HTTPException(
                status_code=400,
                detail="Only PDF and TXT files are supported."
            )

        file_bytes = await file.read()

        if len(file_bytes) > 10 * 1024 * 1024:
            raise HTTPException(
                status_code=413,
                detail="File exceeds the 10 MB limit."
            )

        return ingest_document(
            filename=file.filename,
            file_bytes=file_bytes,
            document_id=document_id
        )

    except HTTPException:
        raise

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Unable to update document."
        )

    finally:
        await file.close()