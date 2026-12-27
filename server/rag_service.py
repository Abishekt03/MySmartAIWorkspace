import os
import chromadb
import re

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
    if collection.count() == 0:
        return {
            "answer": "No documents have been uploaded yet.",
            "sources": []
        }
    results = collection.query(
        query_embeddings=[question_embedding],
        n_results=min(6, collection.count()),
        include=["documents", "metadatas", "distances"]
    )
    # Get all stored chunks for keyword search
    stored = collection.get(
        include=["documents", "metadatas"]
    )

    # Extract meaningful words from the question
    stop_words = {
        "who", "what", "which", "has", "have", "with",
        "the", "and", "are", "for", "from", "worked"
    }

    keywords = [
        word.lower()
        for word in re.findall(r"\b\w+\b", question)
        if len(word) > 2 and word.lower() not in stop_words
    ]

    # Find chunks containing question keywords
    keyword_matches = []

    for chunk_id, document, metadata in zip(
        stored["ids"],
        stored["documents"],
        stored["metadatas"]
    ):
        document_lower = document.lower()

        score = sum(
            1 for keyword in keywords
            if re.search(r"\b" + re.escape(keyword) + r"\b", document_lower)
        )

        if score > 0:
            keyword_matches.append(
                (chunk_id, document, metadata, score)
            )
    MAX_DISTANCE = 0.8
    # Rank by number of matched keywords
    keyword_matches.sort(
        key=lambda item: item[3],
        reverse=True
    )
    # Reciprocal Rank Fusion
    RRF_K = 60

    rrf_scores = {}
    chunk_data = {}

    # Rank semantic search results
    for rank, (chunk_id, document, metadata, distance) in enumerate(
        zip(
            results["ids"][0],
            results["documents"][0],
            results["metadatas"][0],
            results["distances"][0]
        ),
        start=1
    ):
        # Keep the existing distance threshold
        if distance > MAX_DISTANCE:
            continue

        rrf_scores[chunk_id] = (
            rrf_scores.get(chunk_id, 0)
            + 1 / (RRF_K + rank)
        )

        chunk_data[chunk_id] = (document, metadata)

    # Rank keyword search results
    for rank, (chunk_id, document, metadata, score) in enumerate(
        keyword_matches,
        start=1
    ):
        rrf_scores[chunk_id] = (
            rrf_scores.get(chunk_id, 0)
            + 1 / (RRF_K + rank)
        )

        chunk_data[chunk_id] = (document, metadata)

    # Sort chunks by combined RRF score
    ranked_ids = sorted(
        rrf_scores,
        key=rrf_scores.get,
        reverse=True
    )

       # Display hybrid search results
    print("\n===== HYBRID SEARCH RESULTS =====")

    for chunk_id in ranked_ids[:6]:
        document, metadata = chunk_data[chunk_id]

        print(
            metadata.get("filename") if metadata else "Unknown",
            "| RRF Score:", round(rrf_scores[chunk_id], 5),
            "| Chunk ID:", chunk_id
        )

    # Count retrieved chunks per document
    print("\n===== DOCUMENT DISTRIBUTION =====")

    document_counts = {}

    for chunk_id in ranked_ids[:6]:

        document, metadata = chunk_data[chunk_id]

        filename = (
            metadata.get("filename", "Unknown")
            if metadata
            else "Unknown"
        )

        document_counts[filename] = (
            document_counts.get(filename, 0) + 1
        )

    for filename, count in document_counts.items():
        print(f"{filename}: {count} chunks")

    for chunk_id in ranked_ids[:6]:
        document, metadata = chunk_data[chunk_id]

        print(
            metadata.get("filename") if metadata else "Unknown",
            "| RRF Score:", round(rrf_scores[chunk_id], 5),
            "| Chunk ID:", chunk_id
        )

    print("\n===== KEYWORD SEARCH RESULTS =====")

    for chunk_id, document, metadata, score in keyword_matches[:6]:
        print(
            metadata.get("filename") if metadata else "Unknown",
            "| Score:", score,
            "| Chunk ID:", chunk_id
        )
    

    retrieved_documents = []
    sources = []

    for document, metadata, distance in zip(
        results["documents"][0],
        results["metadatas"][0],
        results["distances"][0]
    ):
        if distance <= MAX_DISTANCE:

            filename = (
                metadata.get("filename", "Unknown document")
                if metadata
                else "Unknown document"
            )

            retrieved_documents.append(
                f"Source document: {filename}\n"
                f"Content:\n{document}"
            )

            if metadata and metadata.get("filename"):
                source = metadata["filename"]
            else:
                source = "Sample policy data"

            if source not in sources:
                sources.append(source)

    # Check filtered documents
    print("Documents After Filtering:", retrieved_documents)

    # Return early if no relevant documents exist
    if not ranked_ids:
        return {
            "answer": "I don't have enough information in the uploaded documents.",
            "sources": []
        }

   # Step 4: Prepare context using hybrid search results

    hybrid_documents = []
    hybrid_sources = []

    for chunk_id in ranked_ids[:6]:

        document, metadata = chunk_data[chunk_id]

        filename = (
            metadata.get("filename", "Unknown document")
            if metadata
            else "Unknown document"
        )

        hybrid_documents.append(
            f"Source document: {filename}\n"
            f"Content:\n{document}"
        )

        if filename not in hybrid_sources:
            hybrid_sources.append(filename)

    # Create context for Gemini
    context = "\n\n".join(hybrid_documents)

    print("\n===== HYBRID CONTEXT =====")
    print(context)

    # Step 4: Prepare prompt
    prompt = f"""
You are an AI assistant that answers questions about uploaded documents.

Use only the provided context to answer the user's question.

Instructions:
1. Identify relevant facts from the context.
2. Understand equivalent technical terminology.
   For example, HTML and HTML5 are closely related technologies.
3. If a resume explicitly describes someone developing applications
   using a technology, that is evidence of experience with it.
4. For questions comparing technical skills:
   - Identify technical skills explicitly mentioned for each person.
   - Include programming languages, frameworks, databases,
     development tools, and testing tools.
   - Exclude soft skills, certifications, and project management tools.
   - Count each distinct technical skill only once.
   - Treat obvious naming variations as the same skill.
   - Compare the counts using the available context.
   - Explain the comparison briefly.
   - If the retrieved context contains only partial skill lists,
     clearly state that the comparison is based on available evidence.
   - Do not claim a definitive winner if the evidence is insufficient.
5. Do not invent skills, experience, or personal information.
6. If the available context does not support an answer,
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
        "sources": hybrid_sources
    }