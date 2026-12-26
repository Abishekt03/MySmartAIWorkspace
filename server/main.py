
import logging

logger = logging.getLogger(__name__)
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
from server.rag_service import generate_rag_answer


    
app = FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173"],
    allow_credentials=False,
    allow_methods=["POST", "GET"],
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
        answer = generate_rag_answer(request.question)

        return {
            "question": request.question,
            "answer": answer
        }

    except Exception:
        logger.exception("RAG request failed")

    raise HTTPException(
        status_code=500,
        detail="Unable to generate AI response."
    )