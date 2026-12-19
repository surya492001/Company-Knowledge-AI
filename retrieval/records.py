"""One shared loader for company records.

Everything that needs exact values reads data/extracted_documents.json, which
"Refresh knowledge base" rebuilds from Google Drive. The sample files in data/
are used only when that file does not exist yet.
"""

import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
EXTRACTED_PATH = DATA_DIR / "extracted_documents.json"
ID_FIELDS = ("expense_id", "employee_id", "manager_id", "id")

DEPARTMENT_ALIASES = {
    "information technology": "IT",
    "human resources": "HR",
    "human resource": "HR",
}


def _xml_dict(element):
    return {child.tag: (child.text or "").strip() for child in element}


def _parse(file_name, text):
    """The record as a dict, or None when it is not a JSON/XML record."""
    try:
        if file_name.lower().endswith(".json"):
            obj = json.loads(text)
        elif file_name.lower().endswith(".xml"):
            obj = _xml_dict(ET.fromstring(text))
        else:
            return None
    except (ValueError, ET.ParseError):
        return None
    return obj if isinstance(obj, dict) else None


def _sample_records(file_name):
    path = DATA_DIR / file_name
    if not path.exists():
        return []
    if path.suffix == ".json":
        return json.loads(path.read_text(encoding="utf-8"))
    if path.suffix == ".xml":
        return [_xml_dict(e) for e in ET.parse(path).getroot()]
    return []


def load_records(file_name):
    """Records of one file as dicts, keeping the first of any repeated ID."""
    if EXTRACTED_PATH.exists():
        documents = json.loads(EXTRACTED_PATH.read_text(encoding="utf-8"))
        records = [_parse(file_name, d.get("text", "")) for d in documents
                   if (d.get("metadata") or {}).get("file_name") == file_name]
    else:
        records = _sample_records(file_name)

    unique, seen = [], set()
    for record in records:
        if not isinstance(record, dict):
            continue
        rid = record_id(record)
        if rid is not None and rid in seen:
            continue
        seen.add(rid)
        unique.append(record)
    return unique


def load_texts(name_part):
    """(file_name, text) of every extracted document whose name matches."""
    if not EXTRACTED_PATH.exists():
        return []
    documents = json.loads(EXTRACTED_PATH.read_text(encoding="utf-8"))
    return [(d["metadata"]["file_name"], d.get("text", "")) for d in documents
            if name_part in (d.get("metadata") or {}).get("file_name", "").lower()]


def record_id(record):
    return next((record[k] for k in ID_FIELDS if record.get(k)), None)


def find_departments(question, known):
    """Departments from `known` named in the question, including aliases."""
    text = question.lower()
    found = []
    for dept in known:
        names = [dept.lower()] + [a for a, d in DEPARTMENT_ALIASES.items() if d == dept]
        if dept.lower() == "it":
            # "it" is also a pronoun, so lower case needs a telling neighbour.
            hit = (re.search(r"\bIT\b", question)
                   or re.search(r"\bit('s)? (dep|team|staff|people|manager|head|expen|spend"
                                r"|spent|hardware|salar|project|budget|employ|categor|costs?\b)",
                                re.sub(r"\bdoes it cost", "", text))
                   or re.search(r"\b(for|in|of|manages|leads|heads|runs) it\W*$", text)
                   or any(re.search(rf"\b{n}\b", text) for n in names[1:]))
        else:
            hit = any(re.search(rf"\b{re.escape(n)}\b", text) for n in names)
        if hit:
            found.append(dept)
    return found
