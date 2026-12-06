
import os
from pathlib import Path

from dotenv import load_dotenv
from pinecone import Pinecone, DenseVectorQuery
from sentence_transformers import SentenceTransformer


# --------------------------------------------------
# 1. CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / ".env")

PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")

INDEX_NAME = os.getenv(
    "PINECONE_INDEX_NAME",
    "company-knowledge-ai-v2"
)

NAMESPACE = "company-documents"

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

VECTOR_FIELD = "embedding"

DEFAULT_TOP_K = 5


# --------------------------------------------------
# 2. LOAD EMBEDDING MODEL
# --------------------------------------------------

def load_embedding_model():

    print("Loading embedding model...")

    model = SentenceTransformer(MODEL_NAME)

    print("Embedding model loaded.")

    return model


# --------------------------------------------------
# 3. CONNECT TO PINECONE
# --------------------------------------------------

def connect_pinecone():

    if not PINECONE_API_KEY:
        raise ValueError(
            "PINECONE_API_KEY is missing in your .env file."
        )

    pc = Pinecone(api_key=PINECONE_API_KEY)

    index = pc.Index(INDEX_NAME)

    print(f"Connected to index: {INDEX_NAME}")

    return index


# --------------------------------------------------
# 4. CONVERT QUESTION INTO EMBEDDING
# --------------------------------------------------

def generate_query_embedding(model, question):

    embedding = model.encode(
        question,
        convert_to_numpy=True,
        normalize_embeddings=True
    )

    return embedding.tolist()


# --------------------------------------------------
# 5. SEARCH PINECONE
# --------------------------------------------------

def retrieve_documents(
    question,
    model,
    index,
    top_k=DEFAULT_TOP_K
):

    if not question.strip():
        raise ValueError("Question cannot be empty.")

    print("\nSearching for relevant documents...")

    query_embedding = generate_query_embedding(
        model,
        question
    )

    response = index.documents.search(
        namespace=NAMESPACE,
        top_k=top_k,
        score_by=[
            DenseVectorQuery(
                field=VECTOR_FIELD,
                values=query_embedding
            )
        ],
        include_fields=["*"]
    )

    results = []

    for match in response.matches:

        document = {
            "id": match.id,
            "score": match.score,
            "text": match.get("text", ""),
            "metadata": {
                "file_name": match.get("file_name"),
                "file_type": match.get("file_type"),
                "source": match.get("source"),
                "record_id": match.get("record_id"),
                "chunk_index": match.get("chunk_index"),
                "parent_id": match.get("parent_id"),
                "content_type": match.get("content_type"),
                "page_number": match.get("page_number"),
            }
        }

        results.append(document)

    return results


# --------------------------------------------------
# 6. DISPLAY SEARCH RESULTS
# --------------------------------------------------

def display_results(question, results):

    print("\n========== RETRIEVAL RESULTS ==========")

    print("Question:", question)

    if not results:
        print("\nNo matching documents found.")
        return

    print(f"\nRetrieved {len(results)} documents.")

    for position, result in enumerate(results, start=1):

        print("\n" + "=" * 60)

        print(f"RESULT {position}")

        print("Document ID:", result["id"])

        print("Relevance score:", round(result["score"], 4))

        print("Source file:",
              result["metadata"]["file_name"])

        print("Record ID:",
              result["metadata"]["record_id"])

        print("\nRetrieved text:")

        print(result["text"])

    print("\n========== RETRIEVAL COMPLETED ==========")


# --------------------------------------------------
# 7. MAIN EXECUTION
# --------------------------------------------------

def main():

    print("\n========== COMPANY KNOWLEDGE AI ==========")

    model = load_embedding_model()

    index = connect_pinecone()

    print("\nEnter your question.")
    question = input("Question: ").strip()

    results = retrieve_documents(
        question=question,
        model=model,
        index=index,
        top_k=5
    )

    display_results(question, results)


if __name__ == "__main__":
    main()
