
import json
import xml.etree.ElementTree as ET

from pathlib import Path

import fitz
import pdfplumber

from ingestion.drive_loader import (
    connect_drive,
    download_drive_files
)


# ==========================================
# 1. CONFIGURATION
# ==========================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent

FOLDER_ID = "1fRYuWaHQ7J8kn49zKR_dQjnhpj3uahXw"

OUTPUT_FILE = (
    PROJECT_ROOT / "data" / "extracted_documents.json"
)

REPORT_FILE = (
    PROJECT_ROOT / "data" / "ingestion_report.json"
)


# ==========================================
# 2. STANDARD DOCUMENT STRUCTURE
# ==========================================

def make_document(text, file_info, **extra_metadata):

    return {
        "text": text,

        "metadata": {
            "file_id": file_info["id"],
            "file_name": file_info["name"],
            "file_type": file_info["mimeType"],
            "source": "Google Drive",
            **extra_metadata
        }
    }


# ==========================================
# 3. JSON PARSER
# ==========================================

def parse_json(file_path, file_info):

    with open(
        file_path,
        "r",
        encoding="utf-8-sig"
    ) as file:

        data = json.load(file)

    documents = []

    if isinstance(data, list):

        records = data

    elif isinstance(data, dict):

        list_keys = [
            key for key, value in data.items()
            if isinstance(value, list)
        ]

        if len(data) == 1 and len(list_keys) == 1:

            records = data[list_keys[0]]

        else:

            records = [data]

    else:

        records = [{"value": data}]

    for index, record in enumerate(records):

        record_text = json.dumps(
            record,
            indent=2,
            ensure_ascii=False
        )

        if isinstance(record, dict):

            record_id = (
                record.get("employee_id")
                or record.get("expense_id")
                or record.get("id")
                or f"record_{index + 1}"
            )

        else:

            record_id = f"record_{index + 1}"

        documents.append(
            make_document(
                record_text,
                file_info,
                record_id=str(record_id),
                record_index=index,
                content_type="json_record"
            )
        )

    return documents


# ==========================================
# 4. XML PARSER
# ==========================================

def parse_xml(file_path, file_info):

    tree = ET.parse(file_path)

    root = tree.getroot()

    documents = []

    elements = list(root)

    if not elements:

        elements = [root]

    for index, element in enumerate(elements):

        xml_text = ET.tostring(
            element,
            encoding="unicode"
        )

        record_id = (
            element.findtext("manager_id")
            or element.findtext("id")
            or f"element_{index + 1}"
        )

        documents.append(
            make_document(
                xml_text,
                file_info,
                record_id=str(record_id),
                record_index=index,
                element_name=element.tag,
                content_type="xml_element"
            )
        )

    return documents


# ==========================================
# 5. PDF PARSER
# ==========================================

def parse_pdf(file_path, file_info):

    documents = []

    # Extract PDF text page by page

    with fitz.open(file_path) as pdf:

        for page_number, page in enumerate(
            pdf,
            start=1
        ):

            page_text = page.get_text("text")

            if page_text.strip():

                documents.append(
                    make_document(
                        page_text,
                        file_info,
                        page_number=page_number,
                        content_type="pdf_text"
                    )
                )

    # Extract PDF tables separately

    with pdfplumber.open(file_path) as pdf:

        for page_number, page in enumerate(
            pdf.pages,
            start=1
        ):

            tables = page.extract_tables()

            for table_index, table in enumerate(tables):

                if not table:
                    continue

                table_text = "\n".join(
                    " | ".join(
                        str(cell) if cell is not None else ""
                        for cell in row
                    )
                    for row in table
                )

                if table_text.strip():

                    documents.append(
                        make_document(
                            "PDF Table:\n" + table_text,
                            file_info,
                            page_number=page_number,
                            table_id=f"table_{table_index + 1}",
                            content_type="pdf_table"
                        )
                    )

    if not documents:

        raise ValueError(
            "No readable PDF text or tables found. "
            "This PDF may require OCR."
        )

    return documents


# ==========================================
# 6. FILE TYPE DETECTION AND PARSING
# ==========================================

def process_file(file_path, file_info):

    extension = file_path.suffix.lower()

    print(f"\nProcessing: {file_info['name']}")

    if extension == ".json":

        return parse_json(
            file_path,
            file_info
        )

    elif extension == ".xml":

        return parse_xml(
            file_path,
            file_info
        )

    elif extension == ".pdf":

        return parse_pdf(
            file_path,
            file_info
        )

    else:

        raise NotImplementedError(
            f"Unsupported file format: {extension}"
        )


# ==========================================
# 7. MAIN INGESTION PIPELINE
# ==========================================

def load_previous_documents():

    if not OUTPUT_FILE.exists():
        return []

    with open(OUTPUT_FILE, "r", encoding="utf-8") as file:
        return json.load(file)


def previous_documents_for(file_info, previous, listed_ids):
    """Last good documents of a file that failed this time.

    Also matches by name when the file was replaced in Drive (new ID).
    """

    return [
        document
        for document in previous
        if document["metadata"]["file_id"] == file_info["id"]
        or (
            document["metadata"]["file_name"] == file_info["name"]
            and document["metadata"]["file_id"] not in listed_ids
        )
    ]


def main():

    print("\n========== DOCUMENT INGESTION ==========")

    # STEP 1: Connect to Google Drive

    print("\nStep 1: Connecting to Google Drive...")

    drive = connect_drive()

    # STEP 2: Download files

    print("\nStep 2: Downloading files...")

    downloaded_files, failed_files = download_drive_files(
        drive,
        FOLDER_ID
    )

    # STEP 3: Extract document contents

    print("\nStep 3: Extracting document contents...")

    all_documents = []

    report = []

    # A file that fails keeps its last good documents, so its vectors
    # stay in Pinecone instead of being removed as stale.
    previous = load_previous_documents()

    listed_ids = {
        item["file_info"]["id"]
        for item in downloaded_files + failed_files
    }

    def keep_previous(file_info, reason):

        kept = previous_documents_for(file_info, previous, listed_ids)

        all_documents.extend(kept)

        report.append({

            "file_name": file_info["name"],

            "file_id": file_info["id"],

            "status": "FAILED",

            "reason": reason,

            "kept_documents": len(kept)

        })

    for item in failed_files:

        keep_previous(item["file_info"], item["reason"])

    for item in downloaded_files:

        file_info = item["file_info"]

        file_path = Path(item["file_path"])

        file_name = file_info["name"]

        try:

            documents = process_file(
                file_path,
                file_info
            )

            all_documents.extend(documents)

            report.append({

                "file_name": file_name,

                "file_id": file_info["id"],

                "status": "SUCCESS",

                "extracted_documents": len(documents)

            })

            print(
                f"Successfully extracted "
                f"{len(documents)} documents "
                f"from {file_name}"
            )

        except NotImplementedError as error:

            print(f"Unsupported file: {file_name}")

            report.append({

                "file_name": file_name,

                "status": "UNSUPPORTED",

                "reason": str(error)

            })

        except Exception as error:

            print(
                f"Failed to process {file_name}: {error}"
            )

            keep_previous(file_info, str(error))

    # STEP 4: Save extracted documents

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        OUTPUT_FILE,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            all_documents,
            file,
            indent=4,
            ensure_ascii=False
        )

    # STEP 5: Save ingestion report

    with open(
        REPORT_FILE,
        "w",
        encoding="utf-8"
    ) as file:

        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False
        )

    # STEP 6: Display summary

    successful = sum(
        item["status"] == "SUCCESS"
        for item in report
    )

    failed = sum(
        item["status"] == "FAILED"
        for item in report
    )

    unsupported = sum(
        item["status"] == "UNSUPPORTED"
        for item in report
    )

    print("\n========== INGESTION SUMMARY ==========")

    print("Files downloaded:", len(downloaded_files))

    print("Documents extracted:", len(all_documents))

    print("Successful files:", successful)

    print("Failed files:", failed)

    print("Unsupported files:", unsupported)

    print("\nExtracted documents saved at:")

    print(OUTPUT_FILE)

    print("\nIngestion report saved at:")

    print(REPORT_FILE)

    print("\nDocument ingestion completed!")

    return report


# ==========================================
# 8. EXECUTION
# ==========================================

if __name__ == "__main__":

    main()
