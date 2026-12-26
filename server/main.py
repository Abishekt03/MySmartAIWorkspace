
import logging

from fastapi import File, UploadFile
from server.ingest_documents import ingest_document
from server.ingest_documents import collection
from server.ingest_documents import delete_document

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from server.rag_service import generate_rag_answer

logger = logging.getLogger(__name__)
    
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=False,
    allow_methods=["POST", "GET", "PUT", "DELETE"],
    allow_headers=["Content-Type"],
)


class QuestionRequest(BaseModel):
    question: str


@app.get("/")
def home():
    return {"message": "Welcome to MySmartAIWorkspace API!"}


@app.post("/ask")
def ask_question(request: QuestionRequest):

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
@app.post("/upload")
async def upload_document(file: UploadFile = File(...)):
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

        # Extract, embed and store
        result = ingest_document(file.filename, file_bytes)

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
def get_documents():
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
@app.delete("/documents/{document_id}")
def remove_document(document_id: str):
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

@app.put("/documents/{document_id}")
async def update_document(
    document_id: str,
    file: UploadFile = File(...)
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