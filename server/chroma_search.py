import os
import chromadb

from dotenv import load_dotenv
from google import genai

load_dotenv()

# Gemini client
client = genai.Client(
    api_key=os.getenv("GEMINI_API_KEY")
)

# Connect to existing ChromaDB
chroma = chromadb.PersistentClient(
    path="./chroma_data"
)

# Get existing collection
collection = chroma.get_collection(
    name="company_policies"
)

# Get user question
question = input("Ask a question: ").strip()

if not question:
    raise ValueError("Question cannot be empty.")

# Convert question into embedding
response = client.models.embed_content(
    model="gemini-embedding-001",
    contents=question
)

question_embedding = response.embeddings[0].values

# Search ChromaDB
results = collection.query(
    query_embeddings=[question_embedding],
    n_results=1
)

# Display result
print("\nMost Relevant Document:")
print(results["documents"][0][0])