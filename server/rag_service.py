import os
import chromadb

from dotenv import load_dotenv
from google import genai

load_dotenv()
LLM_MODEL = os.getenv("GEMINI_LLM_MODEL")
EMBEDDING_MODEL = os.getenv("GEMINI_EMBEDDING_MODEL")
# Initialize Gemini
client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

# Connect to existing ChromaDB
chroma = chromadb.PersistentClient(
    path="./chroma_data"
)

collection = chroma.get_collection(
    name="company_policies"
)


def generate_rag_answer(question: str) -> str:

    # Step 1: Generate question embedding
    response = client.models.embed_content(
        model=EMBEDDING_MODEL,
        contents=question
    )

    question_embedding = response.embeddings[0].values

    results = collection.query(
        query_embeddings=[question_embedding],
        n_results=2,
        include=["documents", "metadatas", "distances"]
    )

    MAX_DISTANCE = 0.5

    retrieved_documents = []
    sources = []

    for document, metadata, distance in zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0]
    ):
        if distance <= MAX_DISTANCE:
            retrieved_documents.append(document)

            if metadata and metadata.get("filename"):
                source = metadata["filename"]
            else:
                source = "Sample policy data"

        if source not in sources:
            sources.append(source)

    # Check filtered documents
    print("Documents After Filtering:", retrieved_documents)

    # Return early if no relevant documents exist
    if not retrieved_documents:
        return "I don't have enough information in the uploaded documents."

    # Step 4: Prepare context
    context = "\n".join(retrieved_documents)

    # Step 4: Prepare prompt
    prompt = f"""
You are a company policy assistant.

Answer using only the provided context.

If the context does not contain the answer,
say "I don't have enough information."

Context:
{context}

Question:
{question}
"""

    # Step 5: Generate answer with Gemini LLM
    answer_response = client.models.generate_content(
        model=LLM_MODEL,
        contents=prompt
    )

    return {
        "answer": answer_response.text,
        "sources": sources
    }