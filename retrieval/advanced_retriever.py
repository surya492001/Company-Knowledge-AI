
import os
from pathlib import Path

from dotenv import load_dotenv
from pinecone import Pinecone, DenseVectorQuery, TextQuery
from sentence_transformers import SentenceTransformer, CrossEncoder


# --------------------------------------------------
# 1. CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / ".env")

PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")

INDEX_NAME = os.getenv(
    "PINECONE_INDEX_NAME",
    "company-knowledge-ai-v3"
)

NAMESPACE = "company-documents"

EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"

RERANKER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"

VECTOR_FIELD = "embedding"

CANDIDATE_COUNT = 10
FINAL_RESULT_COUNT = 5

RRF_K = 60

# Always pass the best few results on, even below the threshold: the score
# depends heavily on wording, and the LLM still refuses unsupported answers.
MIN_KEPT_RESULTS = 3

# Relevance threshold for cross-encoder scores.
# We will calibrate this using your actual test results.
MIN_RERANK_SCORE = float(
    os.getenv("MIN_RERANK_SCORE", "0.0")
)


# --------------------------------------------------
# 2. LOAD MODELS
# --------------------------------------------------

def load_models():

    print("Loading embedding model...")

    embedding_model = SentenceTransformer(EMBEDDING_MODEL)

    print("Loading reranking model...")

    reranker = CrossEncoder(RERANKER_MODEL)

    print("Models loaded successfully.")

    return embedding_model, reranker


# --------------------------------------------------
# 3. CONNECT TO PINECONE
# --------------------------------------------------

def connect_pinecone():

    if not PINECONE_API_KEY:
        raise ValueError(
            "PINECONE_API_KEY missing in .env file."
        )

    pc = Pinecone(api_key=PINECONE_API_KEY)

    index = pc.Index(INDEX_NAME)

    print(f"Connected to Pinecone index: {INDEX_NAME}")

    return index


# --------------------------------------------------
# 4. SEMANTIC SEARCH
# --------------------------------------------------

def semantic_search(question, embedding_model, index):

    query_vector = embedding_model.encode(
        question,
        convert_to_numpy=True,
        normalize_embeddings=True
    ).tolist()

    response = index.documents.search(
        namespace=NAMESPACE,
        top_k=CANDIDATE_COUNT,
        score_by=[
            DenseVectorQuery(
                field=VECTOR_FIELD,
                values=query_vector
            )
        ],
        include_fields=["*"]
    )

    return response.matches


# --------------------------------------------------
# 5. KEYWORD SEARCH
# --------------------------------------------------

def keyword_search(question, index):

    response = index.documents.search(
        namespace=NAMESPACE,
        top_k=CANDIDATE_COUNT,
        score_by=[
            TextQuery(
                query=question,
                fields=["text"]
            )
        ],
        include_fields=["*"]
    )

    return response.matches


# --------------------------------------------------
# 6. RECIPROCAL RANK FUSION
# --------------------------------------------------

def reciprocal_rank_fusion(
    semantic_results,
    keyword_results
):

    combined = {}

    result_lists = [
        semantic_results,
        keyword_results
    ]

    for result_list in result_lists:

        for rank, match in enumerate(result_list, start=1):

            document_data = match.to_dict()

            document_id = match.id

            if document_id not in combined:

                combined[document_id] = {
                    "id": document_id,
                    "text": document_data.get("text", ""),
                    "file_name": document_data.get("file_name"),
                    "record_id": document_data.get("record_id"),
                    "metadata": {
                        key: value
                        for key, value in document_data.items()
                        if key not in ["_id", "_score", "text"]
                    },
                    "rrf_score": 0.0
                }

            combined[document_id]["rrf_score"] += (
                1 / (RRF_K + rank)
            )

    fused_results = sorted(
        combined.values(),
        key=lambda item: item["rrf_score"],
        reverse=True
    )

    return fused_results


# --------------------------------------------------
# 7. CROSS-ENCODER RERANKING
# --------------------------------------------------

def rerank_results(
    question,
    documents,
    reranker
):

    if not documents:
        return []

    pairs = [
        (question, document["text"])
        for document in documents
    ]

    scores = reranker.predict(pairs)

    for document, score in zip(documents, scores):

        document["rerank_score"] = float(score)

    reranked_documents = sorted(
        documents,
        key=lambda item: item["rerank_score"],
        reverse=True
    )

    # Keep only results that meet the configured threshold.
    filtered_documents = [
        document
        for position, document in enumerate(reranked_documents)
        if document["rerank_score"] >= MIN_RERANK_SCORE
        or position < MIN_KEPT_RESULTS
    ]

    print("\nReranking scores:")

    for document in reranked_documents:

        print(
            f"{document['file_name']} | "
            f"Record: {document['record_id']} | "
            f"Score: {document['rerank_score']:.4f}"
        )

    print(
        f"\nResults before filtering: {len(reranked_documents)}"
    )

    print(
        f"Results after filtering: {len(filtered_documents)}"
    )

    return filtered_documents[:FINAL_RESULT_COUNT]


# --------------------------------------------------
# 8. COMPLETE HYBRID RETRIEVAL PIPELINE
# --------------------------------------------------

def retrieve(
    question,
    embedding_model,
    reranker,
    index
):

    if not question.strip():
        raise ValueError("Question cannot be empty.")

    print("\n========== HYBRID RETRIEVAL ==========")

    print("\n1. Performing semantic search...")

    semantic_results = semantic_search(
        question,
        embedding_model,
        index
    )

    print(f"Semantic results: {len(semantic_results)}")

    print("\n2. Performing keyword search...")

    keyword_results = keyword_search(
        question,
        index
    )

    print(f"Keyword results: {len(keyword_results)}")

    print("\n3. Combining results using RRF...")

    fused_results = reciprocal_rank_fusion(
        semantic_results,
        keyword_results
    )

    print(f"Combined unique results: {len(fused_results)}")

    print("\n4. Reranking and filtering results...")

    final_results = rerank_results(
        question,
        fused_results,
        reranker
    )

    print(
        f"\nFinal relevant results: {len(final_results)}"
    )

    return final_results


# --------------------------------------------------
# 9. DISPLAY RESULTS
# --------------------------------------------------

def display_results(question, results):

    print("\n========== FINAL RETRIEVED RESULTS ==========")

    print("Question:", question)

    if not results:
        print("\nNo relevant documents found.")
        return

    for position, result in enumerate(results, start=1):

        print("\n" + "=" * 60)

        print(f"RESULT {position}")

        print("Document ID:", result["id"])

        print("File:", result["file_name"])

        print("Record ID:", result["record_id"])

        print("RRF score:", round(result["rrf_score"], 5))

        print(
            "Reranking score:",
            round(result["rerank_score"], 5)
        )

        print("\nRetrieved text:")

        print(result["text"])

    print("\n========== RETRIEVAL COMPLETED ==========")


# --------------------------------------------------
# 10. MAIN
# --------------------------------------------------

def main():

    print("\n========== COMPANY KNOWLEDGE AI ==========")

    embedding_model, reranker = load_models()

    index = connect_pinecone()

    while True:

        question = input(
            "\nEnter your question (or type exit): "
        ).strip()

        if question.lower() in ["exit", "quit"]:
            print("Exiting retriever.")
            break

        if not question:
            print("Please enter a question.")
            continue

        results = retrieve(
            question,
            embedding_model,
            reranker,
            index
        )

        display_results(question, results)


if __name__ == "__main__":
    main()
