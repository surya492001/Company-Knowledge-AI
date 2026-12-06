import json
import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
EXPENSES_PATH = PROJECT_ROOT / "data" / "expenses.json"
CHUNKS_PATH = PROJECT_ROOT / "data" / "chunks.json"


def is_expense_total_question(question):
    """Return True for questions asking for an expense total."""
    question = question.lower()
    expense_words = ("expenditure", "expense", "expenses", "spending")
    total_words = ("total", "overall", "sum")
    return any(word in question for word in expense_words) and any(
        word in question for word in total_words
    )


def format_indian_currency(amount):
    """Format a number using the Indian numbering system."""
    amount = str(int(round(amount)))
    if len(amount) <= 3:
        return f"₹{amount}"

    last_three = amount[-3:]
    remaining = amount[:-3]
    parts = []
    while len(remaining) > 2:
        parts.insert(0, remaining[-2:])
        remaining = remaining[:-2]
    if remaining:
        parts.insert(0, remaining)
    return f"₹{','.join(parts)},{last_three}"


def _extract_records(data):
    """Accept a JSON list or a common object wrapper containing expense rows."""
    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        for key in ("expenses", "records", "items", "data"):
            value = data.get(key)
            if isinstance(value, list):
                return value
        if "department" in data and "amount" in data:
            return [data]
    return []


def load_expense_records(expenses_path=EXPENSES_PATH, chunks_path=CHUNKS_PATH):
    """Load complete expense records; use chunks only if expenses.json is absent."""
    records = []

    if Path(expenses_path).exists():
        with open(expenses_path, "r", encoding="utf-8") as file:
            records = _extract_records(json.load(file))
    elif Path(chunks_path).exists():
        with open(chunks_path, "r", encoding="utf-8") as file:
            chunks = json.load(file)
        for chunk in chunks:
            metadata = chunk.get("metadata", {})
            if metadata.get("file_name") != "expenses.json":
                continue
            try:
                record = json.loads(chunk.get("text", ""))
            except (json.JSONDecodeError, TypeError):
                continue
            if isinstance(record, dict):
                record = dict(record)
                record.setdefault("record_id", metadata.get("record_id"))
                records.append(record)

    expense_records = []
    seen_ids = set()

    for record in records:
        if not isinstance(record, dict):
            continue
        if "department" not in record or "amount" not in record:
            continue
        try:
            amount = float(record["amount"])
        except (ValueError, TypeError):
            continue
        if amount < 0:
            continue

        record_id = (
            record.get("record_id")
            or record.get("expense_id")
            or record.get("id")
            or "Not available"
        )
        if record_id != "Not available":
            if record_id in seen_ids:
                continue
            seen_ids.add(record_id)

        expense_records.append({
            **record,
            "amount": amount,
            "record_id": record_id,
        })

    return expense_records


def _department_requested(question):
    """Extract an explicitly named department, if the question has one."""
    match = re.search(
        r"\b([a-z][a-z& -]{0,40}?)\s+department\b",
        question.lower()
    )
    if not match:
        return None

    candidate = match.group(1).strip()
    candidate = re.sub(
        r"^(what is|what are|tell me|show me|give me|calculate)\s+",
        "",
        candidate
    )
    candidate = re.sub(
        r"\b(the|total|overall|all|company)\b",
        "",
        candidate
    )
    candidate = re.sub(r"\s+", " ", candidate).strip(" -&")
    return candidate or None


def get_expense_total(question, expenses_path=EXPENSES_PATH, chunks_path=CHUNKS_PATH):
    """Calculate expense totals deterministically and return inline citations."""
    if not is_expense_total_question(question):
        return None

    expense_records = load_expense_records(expenses_path, chunks_path)
    if not expense_records:
        return {
            "answer": "I couldn't find any usable expense records in the company data.",
            "sources": [],
            "total": None,
            "department": None,
            "records_used": 0,
        }

    question_lower = question.lower()
    departments = {
        str(record["department"]).strip().lower()
        for record in expense_records
    }
    selected_department = next(
        (
            department for department in departments
            if re.search(rf"\b{re.escape(department)}\b", question_lower)
        ),
        None,
    )

    requested_department = _department_requested(question)
    if requested_department and requested_department not in departments:
        label = requested_department.title()
        return {
            "answer": f"I couldn't find expense records for the {label} department.",
            "sources": [],
            "total": None,
            "department": label,
            "records_used": 0,
        }

    company_wide = any(term in question_lower for term in (
        "overall", "company", "all departments", "entire company"
    ))

    if selected_department:
        matching_records = [
            record for record in expense_records
            if str(record["department"]).strip().lower() == selected_department
        ]
        department_label = selected_department.upper()
    elif company_wide or not requested_department:
        matching_records = expense_records
        department_label = "all departments"
    else:
        matching_records = []
        department_label = requested_department.title()

    if not matching_records:
        return {
            "answer": f"I couldn't find expense records for {department_label}.",
            "sources": [],
            "total": None,
            "department": department_label,
            "records_used": 0,
        }

    total = sum(record["amount"] for record in matching_records)
    sources = [
        {
            "source_number": index,
            "file_name": "expenses.json",
            "record_id": record.get("record_id", "Not available"),
        }
        for index, record in enumerate(matching_records, start=1)
    ]
    citations = " ".join(
        f"[SOURCE {source['source_number']}]"
        for source in sources
    )
    answer = (
        f"The total expenditure for {department_label} is "
        f"{format_indian_currency(total)}. {citations}"
    )

    return {
        "answer": answer,
        "sources": sources,
        "total": total,
        "department": department_label,
        "records_used": len(matching_records),
    }
