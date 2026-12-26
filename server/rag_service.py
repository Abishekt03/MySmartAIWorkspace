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

    # Step 2: Search stored embeddings
    results = collection.query(
        query_embeddings=[question_embedding],
        n_results=2
    )

    # Step 3: Retrieve relevant documents
    retrieved_documents = results["documents"][0]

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

    # Step 5: Generate answer using Gemini LLM
    answer_response = client.models.generate_content(
        model=LLM_MODEL,
        contents=prompt
    )

    return answer_response.text