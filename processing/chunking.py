
import json
import hashlib

from langchain_text_splitters import RecursiveCharacterTextSplitter


# ==========================================
# CONFIGURATION
# ==========================================

PDF_CHUNK_SIZE = 800
PDF_CHUNK_OVERLAP = 120

RECORD_CHUNK_SIZE = 1500
RECORD_CHUNK_OVERLAP = 100


# ==========================================
# TEXT SPLITTERS
# ==========================================

pdf_splitter = RecursiveCharacterTextSplitter(
    chunk_size=PDF_CHUNK_SIZE,
    chunk_overlap=PDF_CHUNK_OVERLAP,
    separators=["\n\n", "\n", ". ", " ", ""]
)

record_splitter = RecursiveCharacterTextSplitter(
    chunk_size=RECORD_CHUNK_SIZE,
    chunk_overlap=RECORD_CHUNK_OVERLAP,
    separators=["\n\n", "\n", ", ", " ", ""]
)


# ==========================================
# GENERATE DETERMINISTIC CHUNK ID
# ==========================================

def generate_chunk_id(text, metadata):

    unique_string = (
        metadata.get("file_id", "")
        + str(metadata.get("record_id", ""))
        + str(metadata.get("page_number", ""))
        + str(metadata.get("table_id", ""))
        + text
    )

    return hashlib.sha256(
        unique_string.encode("utf-8")
    ).hexdigest()


# ==========================================
# FORMAT-AWARE CHUNKING
# ==========================================

def chunk_document(document):

    text = document["text"]

    metadata = document["metadata"]

    file_type = metadata["file_type"]

    file_name = metadata["file_name"]

    chunks = []

    # --------------------------------------
    # JSON
    # --------------------------------------

    if file_name.lower().endswith(".json"):

        if len(text) <= RECORD_CHUNK_SIZE:

            chunks = [text]

        else:

            chunks = record_splitter.split_text(text)

    # --------------------------------------
    # XML
    # --------------------------------------

    elif file_name.lower().endswith(".xml"):

        if len(text) <= RECORD_CHUNK_SIZE:

            chunks = [text]

        else:

            chunks = record_splitter.split_text(text)

    # --------------------------------------
    # PDF
    # --------------------------------------

    elif file_name.lower().endswith(".pdf"):

        if metadata.get("content_type") == "table":

            if len(text) <= PDF_CHUNK_SIZE:

                chunks = [text]

            else:

                chunks = pdf_splitter.split_text(text)

        else:

            chunks = pdf_splitter.split_text(text)

    else:

        raise ValueError(
            f"Unsupported file type: {file_name}"
        )

    # --------------------------------------
    # BUILD CHILD CHUNKS
    # --------------------------------------

    result = []

    for index, chunk_text in enumerate(chunks):

        if not chunk_text.strip():
            continue

        chunk_metadata = metadata.copy()

        chunk_metadata.update({

            "chunk_index": index,

            "parent_id": metadata.get(
                "record_id",
                metadata.get("file_id")
            ),

            "chunk_type": "child",

            "file_format": file_name.split(".")[-1].lower()

        })

        chunk_id = generate_chunk_id(
            chunk_text,
            chunk_metadata
        )

        result.append({

            "chunk_id": chunk_id,

            "text": chunk_text,

            "metadata": chunk_metadata

        })

    return result


# ==========================================
# PROCESS ALL EXTRACTED DOCUMENTS
# ==========================================

def process_all_documents(documents):

    all_chunks = []

    for document in documents:

        chunks = chunk_document(document)

        all_chunks.extend(chunks)

    return all_chunks


# ==========================================
# MAIN
# ==========================================

def main():

    with open(
        "data/extracted_documents.json",
        "r",
        encoding="utf-8"
    ) as file:

        documents = json.load(file)

    chunks = process_all_documents(documents)

    with open(
        "data/chunks.json",
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            chunks,
            file,
            indent=2,
            ensure_ascii=False
        )

    print("========== CHUNKING SUMMARY ==========")

    print("Documents:", len(documents))

    print("Chunks:", len(chunks))

    print("\nFirst chunk:")

    print(json.dumps(
        chunks[0],
        indent=2,
        ensure_ascii=False
    ))

    print("\nChunking completed successfully!")


if __name__ == "__main__":

    main()
