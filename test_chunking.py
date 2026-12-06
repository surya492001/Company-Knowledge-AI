
import json
from pathlib import Path

# Project paths
PROJECT_ROOT = Path(__file__).resolve().parent
CHUNKS_FILE = PROJECT_ROOT / "data" / "chunks.json"


def test_chunking():

    print("\n========== CHUNKING TEST ==========\n")

    # 1. Check whether chunks.json exists
    if not CHUNKS_FILE.exists():
        print("ERROR: chunks.json not found!")
        print("Run the chunking module first:")
        print("python -m processing.chunking")
        return

    # 2. Load generated chunks
    with open(CHUNKS_FILE, "r", encoding="utf-8") as file:
        chunks = json.load(file)

    # 3. Check whether chunks were generated
    if not chunks:
        print("ERROR: No chunks found!")
        return

    print(f"Total chunks generated: {len(chunks)}")

    # 4. Validate each chunk
    required_fields = ["chunk_id", "text", "metadata"]

    errors = []

    for index, chunk in enumerate(chunks, start=1):

        # Check required fields
        for field in required_fields:
            if field not in chunk:
                errors.append(
                    f"Chunk {index}: Missing field '{field}'"
                )

        # Check text
        if not chunk.get("text", "").strip():
            errors.append(f"Chunk {index}: Empty text")

        # Check metadata
        metadata = chunk.get("metadata", {})

        if not metadata:
            errors.append(f"Chunk {index}: Missing metadata")
        else:
            if "file_name" not in metadata:
                errors.append(
                    f"Chunk {index}: Missing file_name in metadata"
                )

            if "chunk_index" not in metadata:
                errors.append(
                    f"Chunk {index}: Missing chunk_index in metadata"
                )

    # 5. Display validation results
    print("\n========== VALIDATION RESULTS ==========\n")

    if errors:
        print(f"Found {len(errors)} errors:")
        for error in errors:
            print("-", error)
    else:
        print("All chunks passed validation!")

    # 6. Display sample chunks
    print("\n========== SAMPLE CHUNKS ==========\n")

    for index, chunk in enumerate(chunks[:5], start=1):

        print(f"\nChunk {index}")
        print("-" * 50)

        print("Chunk ID:", chunk.get("chunk_id"))
        print("Text:", chunk.get("text", "")[:300])

        metadata = chunk.get("metadata", {})

        print("File:", metadata.get("file_name"))
        print("File format:", metadata.get("file_format"))
        print("Chunk index:", metadata.get("chunk_index"))
        print("Parent ID:", metadata.get("parent_id"))
        print("Chunk type:", metadata.get("chunk_type"))

    # 7. Display file-wise chunk count
    print("\n========== FILE-WISE CHUNK COUNT ==========\n")

    file_counts = {}

    for chunk in chunks:
        file_name = chunk.get("metadata", {}).get(
            "file_name", "Unknown"
        )

        file_counts[file_name] = file_counts.get(file_name, 0) + 1

    for file_name, count in file_counts.items():
        print(f"{file_name}: {count} chunks")

    print("\n========== TEST COMPLETED ==========\n")


if __name__ == "__main__":
    test_chunking()
