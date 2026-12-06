
import os
import re
from pathlib import Path

from dotenv import load_dotenv
from openai import OpenAI

from retrieval.advanced_retriever import (
    load_models,
    connect_pinecone,
    retrieve
)


# --------------------------------------------------
# 1. CONFIGURATION
# --------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent

load_dotenv(PROJECT_ROOT / ".env")

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")

OPENROUTER_MODEL = os.getenv(
    "OPENROUTER_MODEL",
    "openrouter/free"
)

MIN_RERANK_SCORE = float(
    os.getenv("MIN_RERANK_SCORE", "0.0")
)

NO_ANSWER = (
    "I couldn't find this information in "
    "the available company documents."
)

SERVICE_UNAVAILABLE = (
    "The AI service is temporarily unavailable. "
    "Please try again later."
)


# --------------------------------------------------
# 2. CONNECT TO OPENROUTER
# --------------------------------------------------

def connect_llm():

    if not OPENROUTER_API_KEY:
        raise ValueError(
            "OPENROUTER_API_KEY is missing in your .env file."
        )

    client = OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=OPENROUTER_API_KEY,
        timeout=60.0
    )

    print("Connected to OpenRouter successfully.")

    return client


# --------------------------------------------------
# 3. FILTER DOCUMENTS BY RELEVANCE
# --------------------------------------------------

def filter_relevant_documents(retrieved_documents):

    relevant_documents = []

    print("\n========== EVIDENCE FILTERING ==========")

    for document in retrieved_documents:

        score = document.get("rerank_score")

        if score is None:
            print(
                f"Rejected {document.get('file_name')}: "
                "Missing reranking score."
            )
            continue

        score = float(score)

        if score >= MIN_RERANK_SCORE:

            relevant_documents.append(document)

            print(
                f"Accepted {document.get('file_name')} | "
                f"Score: {score:.4f}"
            )

        else:

            print(
                f"Rejected {document.get('file_name')} | "
                f"Score: {score:.4f}"
            )

    print(
        f"\nAccepted documents: "
        f"{len(relevant_documents)}"
    )

    print("========================================")

    return relevant_documents


# --------------------------------------------------
# 4. PREPARE CONTEXT AND SOURCE REFERENCES
# --------------------------------------------------

def prepare_context(retrieved_documents):

    context_parts = []
    sources = []

    for document in retrieved_documents:

        if isinstance(document, dict):

            text = document.get("text", "")

            metadata = document.get("metadata") or {}

            file_name = (
                document.get("file_name")
                or metadata.get("file_name")
                or "Unknown document"
            )

            record_id = (
                document.get("record_id")
                or metadata.get("record_id")
                or document.get("id")
                or "Unknown"
            )

        else:

            document_data = document.to_dict()

            text = document_data.get("text", "")

            file_name = document_data.get(
                "file_name",
                "Unknown document"
            )

            record_id = document_data.get(
                "record_id",
                document.id
            )

        if not text or not text.strip():
            continue

        # Assign source numbers only to usable documents.
        source_number = len(sources) + 1

        context_parts.append(
            f"""
SOURCE [{source_number}]
File: {file_name}
Record ID: {record_id}

Content:
{text}
"""
        )

        sources.append({
            "source_number": source_number,
            "file_name": file_name,
            "record_id": record_id
        })

    context = "\n\n".join(context_parts)

    return context, sources


# --------------------------------------------------
# 5. CREATE STRICT RAG PROMPT
# --------------------------------------------------

def create_prompt(question, context):

    return f"""
You are Company Knowledge AI.

Answer the user's question using ONLY the
company documents provided below.

STRICT EVIDENCE RULES:

1. Use only information present in the supplied context.
2. Never use your general knowledge.
3. Never invent employee details, policies, figures,
   dates, or company information.
4. Do not assume that missing information is true.
5. If the context does not contain sufficient evidence,
   respond exactly:

   "{NO_ANSWER}"

6. Every factual answer must include citations.
7. Cite only source numbers that directly support
   the statement.
8. Use this citation format: [SOURCE 1].
9. Do not cite a document merely because it was retrieved.
10. If the answer is only partially supported, explain
    the limitation rather than guessing.
11. Do not combine details from unrelated employee
    records or departments.
12. Company expense amounts in the supplied company dataset are in
    Indian rupees (INR). Use the ₹ symbol and Indian digit grouping
    (for example, ₹2,50,000). Never convert an amount to dollars or use
    the $ symbol unless the source explicitly states USD.

COMPANY DOCUMENT CONTEXT:

{context}

USER QUESTION:

{question}

Give a concise and factual answer.
"""


# --------------------------------------------------
# 6. VALIDATE ANSWER CITATIONS
# --------------------------------------------------

def validate_answer(answer, sources):

    if not answer or not answer.strip():
        return False, []

    # Detect the expected no-information response.
    if NO_ANSWER.lower() in answer.lower():
        return True, []

    # Extract citations such as [SOURCE 1], [SOURCE 2].
    cited_numbers = set(
        int(number)
        for number in re.findall(
            r"\[SOURCE\s+(\d+)\]",
            answer,
            flags=re.IGNORECASE
        )
    )

    valid_numbers = {
        source["source_number"]
        for source in sources
    }

    # Reject answers without citations.
    if not cited_numbers:
        print("\nValidation failed: No citations found.")
        return False, []

    # Reject references to nonexistent sources.
    invalid_numbers = cited_numbers - valid_numbers

    if invalid_numbers:

        print(
            "\nValidation failed: Invalid source references:",
            invalid_numbers
        )

        return False, []

    # Return only the sources actually cited.
    cited_sources = [
        source
        for source in sources
        if source["source_number"] in cited_numbers
    ]

    return True, cited_sources


# --------------------------------------------------
# 7. GENERATE ANSWER USING OPENROUTER
# --------------------------------------------------

def generate_answer(
    client,
    question,
    retrieved_documents
):

    if not retrieved_documents:

        return {
            "answer": NO_ANSWER,
            "sources": []
        }

    # Step 1: Filter evidence again before sending
    # it to the LLM.
    relevant_documents = filter_relevant_documents(
        retrieved_documents
    )

    if not relevant_documents:

        return {
            "answer": NO_ANSWER,
            "sources": []
        }

    # Step 2: Prepare context.
    context, sources = prepare_context(
        relevant_documents
    )

    if not context.strip():

        return {
            "answer": NO_ANSWER,
            "sources": []
        }

    # Step 3: Create prompt.
    prompt = create_prompt(
        question,
        context
    )

    try:

        print("\nGenerating answer using OpenRouter...")

        response = client.chat.completions.create(

            model=OPENROUTER_MODEL,

            messages=[
                {
                    "role": "system",
                    "content": (
                        "You are a strict company-data "
                        "RAG assistant. Answer only from "
                        "the supplied evidence."
                    )
                },
                {
                    "role": "user",
                    "content": prompt
                }
            ],

            temperature=0.1,

            max_tokens=1000
        )

        # Handle empty and block-style responses from OpenAI-compatible APIs.
        answer = None
        choices = getattr(response, "choices", None) if response else None

        if choices:
            message = getattr(choices[0], "message", None)
            answer = getattr(message, "content", None)

        if isinstance(answer, list):
            text_parts = []
            for block in answer:
                if isinstance(block, dict):
                    block_text = block.get("text")
                else:
                    block_text = getattr(block, "text", None)
                if isinstance(block_text, str):
                    text_parts.append(block_text)
            answer = "\\n".join(text_parts)

        if not isinstance(answer, str) or not answer.strip():
            print("OpenRouter returned an empty or unusable response.")
            return {
                "answer": SERVICE_UNAVAILABLE,
                "sources": []
            }

        answer = answer.strip()

        # Step 4: Validate citations.
        print("\nValidating answer evidence...")

        is_valid, cited_sources = validate_answer(
            answer,
            sources
        )

        if not is_valid:

            print("Answer rejected by evidence validation.")

            return {
                "answer": NO_ANSWER,
                "sources": []
            }

        print("Answer passed citation validation.")

        return {
            "answer": answer,
            "sources": cited_sources
        }

    except Exception as error:

        print("\nOpenRouter API Error:", error)

        return {
            "answer": SERVICE_UNAVAILABLE,
            "sources": []
        }


# --------------------------------------------------
# 8. DISPLAY ANSWER AND SOURCES
# --------------------------------------------------

def display_answer(result):

    print("\n" + "=" * 60)

    print("\nANSWER:\n")

    print(result["answer"])

    print("\n" + "-" * 60)

    print("SUPPORTING SOURCES:\n")

    if result["sources"]:

        for source in result["sources"]:

            print(
                f"[SOURCE {source['source_number']}] "
                f"{source['file_name']} "
                f"(Record ID: {source['record_id']})"
            )

    else:

        print("No supporting sources available.")

    print("\n" + "=" * 60)


# --------------------------------------------------
# 9. MAIN CHATBOT
# --------------------------------------------------

def main():

    print("\n========== COMPANY KNOWLEDGE AI ==========")

    print("\nLoading embedding and reranking models...")

    embedding_model, reranker = load_models()

    print("\nConnecting to Pinecone...")

    index = connect_pinecone()

    print("\nConnecting to OpenRouter...")

    client = connect_llm()

    print("\nChatbot is ready!")

    print("Ask questions about your company documents.")

    print("Type 'exit' to stop.\n")

    while True:

        question = input("\nYou: ").strip()

        if question.lower() in ["exit", "quit"]:

            print("\nExiting Company Knowledge AI.")

            break

        if not question:
            continue

        try:

            print("\nSearching company documents...")

            retrieved_documents = retrieve(
                question,
                embedding_model,
                reranker,
                index
            )

            print(
                f"\nRetrieved documents: "
                f"{len(retrieved_documents)}"
            )

            # Retrieval debugging.
            print("\n--- RETRIEVAL DEBUG ---")

            for i, doc in enumerate(
                retrieved_documents,
                start=1
            ):

                print(f"\nDocument {i}:")

                print(doc)

            print("\n--- END RETRIEVAL DEBUG ---")

            # Generate and validate the answer.
            result = generate_answer(
                client,
                question,
                retrieved_documents
            )

            display_answer(result)

        except Exception as error:

            print("\nAn error occurred:", error)


# --------------------------------------------------
# 10. EXECUTION
# --------------------------------------------------

if __name__ == "__main__":
    main()
