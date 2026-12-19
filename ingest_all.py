"""One-command refresh of the knowledge base after your data changes.

Steps: Google Drive download + extract -> chunk -> embed + upload to Pinecone
-> delete vectors of old/removed chunks (so answers never use stale data).
A file that fails to download or extract keeps its previous data.

Run:  python ingest_all.py      (or use the button on the KB Tools page)
"""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
os.chdir(ROOT)  # processing/chunking.py uses paths relative to the project root


def remove_stale(vs, log=print):
    """Delete vectors in Pinecone that are not in the freshly built chunks."""
    new_ids = {str(c["chunk_id"]) for c in vs.load_chunks()}
    index = vs.connect_pinecone().Index(vs.INDEX_NAME)
    existing = {d.id for d in index.documents.list(namespace=vs.NAMESPACE)}
    stale = sorted(existing - new_ids)
    for i in range(0, len(stale), 100):
        index.documents.delete(namespace=vs.NAMESPACE, ids=stale[i:i + 100])
    log(f"Removed {len(stale)} stale vector(s); {len(new_ids)} current chunk(s).")
    return len(stale)


def run_ingestion(log=print):
    """Refresh everything; return a list of problems (empty = fully up to date)."""
    from ingestion import document_loader
    from processing import chunking
    from retrieval import vector_store as vs

    log("1/4 Downloading from Google Drive and extracting text...")
    report = document_loader.main()
    problems = []
    for item in report:
        if item["status"] == "FAILED":
            kept = ("its previous data was kept" if item["kept_documents"]
                    else "it has no previous data to fall back on")
            problems.append(f"{item['file_name']} was not updated, {kept}. {item['reason']}")
        elif item["status"] == "UNSUPPORTED":
            problems.append(f"{item['file_name']} was skipped. {item['reason']}")
    for problem in problems:
        log(f"Problem: {problem}")
    log("2/4 Splitting into chunks...")
    chunking.main()
    log("3/4 Embedding and uploading to Pinecone...")
    vs.main()
    log("4/4 Removing stale vectors...")
    try:
        remove_stale(vs, log)
    except Exception as error:  # new data is already live; cleanup is optional
        problems.append(f"Old vectors could not be removed, so search may still find deleted data. {error}")
        log(f"Problem: {problems[-1]}")
    if problems:
        log(f"Finished with {len(problems)} problem(s). The knowledge base is NOT fully up to date.")
    else:
        log("Done. Knowledge base is up to date.")
    return problems


if __name__ == "__main__":
    sys.exit(1 if run_ingestion() else 0)
