import os
import math

from dotenv import load_dotenv
from google import genai

load_dotenv()

client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

sentences = [
    "I love programming.",
    "I enjoy writing code.",
    "The weather is sunny."
]

response = client.models.embed_content(
    model="gemini-embedding-001",
    contents=sentences
)

embeddings = [
    item.values for item in response.embeddings
]


def cosine_similarity(a, b):
    dot_product = sum(x * y for x, y in zip(a, b))

    magnitude_a = math.sqrt(sum(x * x for x in a))
    magnitude_b = math.sqrt(sum(y * y for y in b))

    return dot_product / (magnitude_a * magnitude_b)


similarity_1 = cosine_similarity(
    embeddings[0],
    embeddings[1]
)

similarity_2 = cosine_similarity(
    embeddings[0],
    embeddings[2]
)

print("Programming vs Writing Code:", similarity_1)
print("Programming vs Weather:", similarity_2)