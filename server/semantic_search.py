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


document_response = client.models.embed_content(
    model="gemini-embedding-001",
    contents=documents
)

document_embeddings = [
    item.values for item in document_response.embeddings
]


question = input("Ask a question: ")

question_response = client.models.embed_content(
    model="gemini-embedding-001",
    contents=question
)

question_embedding = question_response.embeddings[0].values


similarities = []

for index, embedding in enumerate(document_embeddings):
    score = cosine_similarity(
        question_embedding,
        embedding
    )

    similarities.append((score, documents[index]))


similarities.sort(reverse=True)

print("\nMost Relevant Document:")
print(similarities[0][1])

print("\nSimilarity Score:")
print(similarities[0][0])