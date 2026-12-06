
import os
import json
from pathlib import Path

from dotenv import load_dotenv
from pinecone import Pinecone
from sentence_transformers import SentenceTransformer


# 1. CONFIGURATION

PROJECT_ROOT = Path(__file__).resolve().parent.parent

CHUNKS_FILE = PROJECT_ROOT / "data" / "chunks.json"

load_dotenv(PROJECT_ROOT / ".env")

PINECONE_API_KEY = os.getenv("PINECONE_API_KEY")

INDEX_NAME = os.getenv(
    "PINECONE_INDEX_NAME",
    "company-knowledge-ai-v3"
)

MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

DIMENSION = 384

NAMESPACE = "company-documents"

BATCH_SIZE = 100


# 2. LOAD CHUNKS

def load_chunks():

    if not CHUNKS_FILE.exists():
        raise FileNotFoundError(
            f"Chunks file not found: {CHUNKS_FILE}"
        )

    with open(CHUNKS_FILE, "r", encoding="utf-8") as file:
        chunks = json.load(file)

    if not chunks:
        raise ValueError("No chunks found.")

    print(f"Loaded {len(chunks)} chunks.")

    return chunks


# 3. LOAD EMBEDDING MODEL

def load_embedding_model():

    print("\nLoading embedding model...")

    model = SentenceTransformer(MODEL_NAME)

    print("Embedding model loaded.")

    return model


# 4. CONNECT TO PINECONE

def connect_pinecone():

    if not PINECONE_API_KEY:
        raise ValueError("PINECONE_API_KEY missing in .env")

    pc = Pinecone(api_key=PINECONE_API_KEY)

    print("Connected to Pinecone.")

    return pc


# 5. CREATE INDEX

def create_index(pc):

    existing_indexes = [
        item.name for item in pc.indexes.list()
    ]

    if INDEX_NAME in existing_indexes:
        print(f"Index '{INDEX_NAME}' already exists.")
        return

    print(f"Creating index: {INDEX_NAME}")

    schema = {
        "fields": {
            "embedding": {
                "type": "dense_vector",
                "dimension": DIMENSION,
                "metric": "cosine"
            },
            "text": {
                "type": "string",
                "full_text_search": {
                    "language": "en",
                    "stemming": True
                }
            }
        }
    }

    pc.indexes.create(
        name=INDEX_NAME,
        schema=schema
    )

    print("Index creation request submitted.")


# 6. PREPARE DOCUMENT

def prepare_document(chunk, embedding):

    document = {
        "_id": str(chunk["chunk_id"]),
        "embedding": embedding.tolist(),
        "text": chunk["text"]
    }

    metadata = chunk.get("metadata", {})

    for key, value in metadata.items():

        if value is None:
            continue

        if isinstance(value, (str, int, float, bool)):
            document[key] = value

        elif isinstance(value, list):
            document[key] = json.dumps(value)

        else:
            document[key] = json.dumps(value)

    return document


# 7. UPLOAD DOCUMENTS

def store_chunks(pc, model, chunks):

    index = pc.Index(INDEX_NAME)

    total = len(chunks)

    print("\nGenerating embeddings and uploading...")

    for start in range(0, total, BATCH_SIZE):

        batch = chunks[start:start + BATCH_SIZE]

        texts = [chunk["text"] for chunk in batch]

        embeddings = model.encode(
            texts,
            convert_to_numpy=True,
            normalize_embeddings=True
        )

        documents = []

        for chunk, embedding in zip(batch, embeddings):

            documents.append(
                prepare_document(chunk, embedding)
            )

        index.documents.upsert(
            namespace=NAMESPACE,
            documents=documents
        )

        uploaded = min(start + len(batch), total)

        print(f"Uploaded {uploaded}/{total} documents.")

    print("Document upload requests completed.")


# 8. VERIFY INDEX

def verify_index(pc):

    details = pc.indexes.describe(name=INDEX_NAME)

    print("\n========== INDEX DETAILS ==========")

    print("Index:", INDEX_NAME)
    print("Status:", details.status)

    print("Namespace:", NAMESPACE)


# 9. MAIN

def main():

    print("\n========== COMPANY KNOWLEDGE AI ==========")

    chunks = load_chunks()

    model = load_embedding_model()

    pc = connect_pinecone()

    create_index(pc)

    # Wait until the index is ready before uploading.
    import time

    while True:

        details = pc.indexes.describe(name=INDEX_NAME)

        if details.status["ready"]:
            break

        print("Waiting for Pinecone index to become ready...")
        time.sleep(2)

    print("Pinecone index is ready.")

    store_chunks(pc, model, chunks)

    verify_index(pc)

    print("\n========== VECTOR STORE COMPLETED ==========")


if __name__ == "__main__":
    main()
