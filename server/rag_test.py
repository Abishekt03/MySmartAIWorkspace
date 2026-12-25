import os
import math

from dotenv import load_dotenv
from google import genai

load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

documents = [
    "Python is a programming language used for AI development.",
    "Employees receive 24 days of annual vacation leave.",
    "FastAPI is a Python framework for building backend APIs."
]


def cosine_similarity(a, b):
    dot_product = sum(x * y for x, y in zip(a, b))

    magnitude_a = math.sqrt(sum(x * x for x in a))
    magnitude_b = math.sqrt(sum(y * y for y in b))

    return dot_product / (magnitude_a * magnitude_b)


# Convert documents into embeddings
document_response = client.models.embed_content(
    model="gemini-embedding-001",
    contents=documents
)

document_embeddings = [
    item.values for item in document_response.embeddings
]


# Get user question
question = input("Ask a question: ").strip()

if not question:
    raise ValueError("Question cannot be empty.")


# Convert question into embedding
question_response = client.models.embed_content(
    model="gemini-embedding-001",
    contents=question
)

question_embedding = question_response.embeddings[0].values


# Find the most relevant document
similarities = []

for index, embedding in enumerate(document_embeddings):
    score = cosine_similarity(
        question_embedding,
        embedding
    )

    similarities.append((score, documents[index]))

best_match = max(similarities, key=lambda item: item[0])

retrieved_document = best_match[1]


# Build a prompt using retrieved information
prompt = f"""
You are an AI assistant answering questions using
retrieved company documents.

Use the provided context to answer the question.

Important instructions:
1. Answer using only information from the context.
2. Understand similar meanings of words.
3. For example, "holidays", "vacation", and
   "annual leave" may refer to the same concept.
4. If the context contains the answer, provide it clearly.
5. Do not invent information.
6. If the context genuinely does not contain the answer,
   respond with "I don't have enough information."

Context:
{retrieved_document}

User Question:
{question}

Answer:
"""
# Generate an answer using Gemini
response = client.models.generate_content(
    model="gemini-3.5-flash-lite",
    contents=prompt
)

print("\nRetrieved Document:")
print(retrieved_document)

print("\nAI Answer:")
print(response.text)