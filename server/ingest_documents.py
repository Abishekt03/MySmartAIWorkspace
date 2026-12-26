import os
import chromadb

from dotenv import load_dotenv
from google import genai

load_dotenv()
EMBEDDING_MODEL = os.getenv("GEMINI_EMBEDDING_MODEL")
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))

# Connect to a persistent local vector database
chroma = chromadb.PersistentClient(path="./chroma_data")

collection = chroma.get_or_create_collection(
    name="company_policies"
)

# Sample company documents
documents = [
    "Employees receive 24 days of annual vacation leave.",
    "Employees can work from home three days per week.",
    "Employees receive health insurance benefits."
]

ids = ["policy_1", "policy_2", "policy_3"]

# Generate embeddings
response = client.models.embed_content(
    model=EMBEDDING_MODEL,
    contents=documents
)

embeddings = [
    item.values for item in response.embeddings
]

# Store embeddings and original text
collection.upsert(
    ids=ids,
    documents=documents,
    embeddings=embeddings
)

print("Documents successfully stored in ChromaDB!")
print("Total documents:", collection.count())