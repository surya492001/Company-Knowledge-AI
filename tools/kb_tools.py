"""Custom agent tools on top of the company-knowledge RAG.

1. summarize_knowledge_base  - concise, cited brief of a file or topic.
2. generate_document         - fills a user-defined template using only KB facts.

Both tools call the same OpenRouter model as the RAG chatbot (.env:
OPENROUTER_API_KEY, OPENROUTER_MODEL) and the same hybrid retriever.
Heavy imports are lazy so the module loads fast and can be tested offline.
"""

import json
import os
import re
from pathlib import Path

from dotenv import load_dotenv
from langchain_core.tools import tool

from retrieval.structured_query import format_amounts, misplaced_amounts

PROJECT_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(PROJECT_ROOT / ".env")

EXTRACTED_PATH = PROJECT_ROOT / "data" / "extracted_documents.json"
OPENROUTER_MODEL = os.getenv("OPENROUTER_MODEL", "openrouter/free")
NOT_FOUND = "Not found in knowledge base"
NO_EVIDENCE = (
    "I couldn't find this information in the available company documents."
)

# Built-in templates; the agent can also receive any custom template text.
TEMPLATES = {
    "employee_profile": (
        "# Employee Profile\n"
        "- Name:\n- Employee ID:\n- Department:\n- Role:\n- Department manager:\n"
        "## Summary\n"
    ),
    "department_brief": (
        "# Department Brief\n"
        "- Department:\n- Manager:\n- Headcount:\n- Annual expenditure:\n"
        "## Notes\n"
    ),
    "policy_summary": (
        "# Policy Summary\n"
        "## Purpose\n## Key entitlements\n## Approval process\n## Exceptions\n"
    ),
}

_state = {}


# ---------------------------------------------------------------- helpers
def _retrieval():
    """Load embedding model, reranker and Pinecone index once."""
    if not _state.get("index"):
        from retrieval.advanced_retriever import connect_pinecone, load_models

        embedding_model, reranker = load_models()
        _state.update(
            embedding_model=embedding_model,
            reranker=reranker,
            index=connect_pinecone(),
        )
    return _state["embedding_model"], _state["reranker"], _state["index"]


def _search(query):
    """Hybrid retrieval with wider recall than the chatbot uses.

    Summaries and generated documents often need every record of a topic
    (e.g. all IT expenses), so keep more candidates and relax the rerank
    cut-off for this call only; the LLM then picks what is relevant.
    """
    from retrieval import advanced_retriever as ar

    embedding_model, reranker, index = _retrieval()
    saved = (ar.CANDIDATE_COUNT, ar.FINAL_RESULT_COUNT, ar.MIN_RERANK_SCORE)
    ar.CANDIDATE_COUNT, ar.FINAL_RESULT_COUNT, ar.MIN_RERANK_SCORE = 20, 10, -10.0
    try:
        return ar.retrieve(query, embedding_model, reranker, index)
    finally:
        ar.CANDIDATE_COUNT, ar.FINAL_RESULT_COUNT, ar.MIN_RERANK_SCORE = saved


def _local_docs(file_name):
    """All extracted records of a file (case-insensitive substring match)."""
    data = json.loads(EXTRACTED_PATH.read_text(encoding="utf-8"))
    key = file_name.lower().strip()
    docs = []
    for i, item in enumerate(data, start=1):
        meta = item.get("metadata") or {}
        name = meta.get("file_name") or ""
        if key in name.lower() and item.get("text", "").strip():
            docs.append({
                "text": item["text"],
                "file_name": name,
                "record_id": meta.get("record_id") or f"record-{i}",
            })
    return docs


def _build_context(docs):
    """Number the evidence like the RAG chatbot does: SOURCE [n]."""
    parts, sources = [], []
    for doc in docs:
        meta = doc.get("metadata") or {}
        text = (doc.get("text") or "").strip()
        if not text:
            continue
        n = len(sources) + 1
        file_name = doc.get("file_name") or meta.get("file_name") or "Unknown"
        record_id = doc.get("record_id") or meta.get("record_id") or doc.get("id")
        parts.append(f"SOURCE [{n}]\nFile: {file_name}\nRecord: {record_id}\n{text}")
        sources.append({"n": n, "file_name": file_name, "record_id": record_id})
    return "\n\n".join(parts), sources


def _complete(system, user, max_tokens=2500):
    """One OpenRouter chat call.

    Free models are often "reasoning" models: hidden thinking uses up
    max_tokens, leaving the answer empty or cut off (finish_reason 'length').
    So we give a generous budget and retry with a bigger one when that happens.
    """
    from openai import OpenAI

    api_key = os.getenv("OPENROUTER_API_KEY")
    if not api_key:
        raise RuntimeError("OPENROUTER_API_KEY is missing in .env")
    client = OpenAI(
        base_url="https://openrouter.ai/api/v1", api_key=api_key, timeout=60.0
    )
    budget, last_text, last_error = max_tokens, "", None
    for attempt in range(3):
        try:
            response = client.chat.completions.create(
                model=OPENROUTER_MODEL,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                ],
                temperature=0,
                max_tokens=budget,
            )
        except Exception as error:  # timeout / rate limit on a free model
            last_error = error
            continue
        choices = getattr(response, "choices", None)
        if not choices:
            continue
        text = choices[0].message.content
        text = text if isinstance(text, str) else ""
        text = re.sub(r"<think>.*?</think>", "", text, flags=re.S).strip()
        if text:
            last_text = text
            if choices[0].finish_reason != "length":
                return text
        budget = int(budget * 1.6)  # empty or truncated: retry with more room
    if last_text:
        return last_text  # truncated, but better than nothing
    raise RuntimeError(f"The model gave no usable response ({last_error or 'empty'}).")


def _complete_checked(context, system, user, max_tokens):
    """_complete, but never return an amount with digits added or lost."""
    for _ in range(3):
        answer = _complete(system, user, max_tokens)
        if not misplaced_amounts(answer, context):
            return answer
    raise RuntimeError("The model kept miscopying amounts. Please try again.")


def _finish(answer, sources):
    """Keep only valid citations; reject answers with no grounding."""
    cited = sorted(
        {int(n) for n in re.findall(r"\[(\d+)\]", answer)
         if 1 <= int(n) <= len(sources)}
    )
    if not cited:
        return NO_EVIDENCE
    lines = [
        f"[{s['n']}] {s['file_name']} (record: {s['record_id']})"
        for s in sources if s["n"] in cited
    ]
    return answer + "\n\nSources:\n" + "\n".join(lines)


# ------------------------------------------------------------ core logic
def summarize(topic="", file_name="", max_words=150):
    if not topic.strip() and not file_name.strip():
        return "Provide a topic or a file_name to summarize."
    if file_name.strip():
        docs = _local_docs(file_name)
        if not docs:
            return f"No document matching '{file_name}' was found."
    else:
        docs = _search(topic)
    context, sources = _build_context(docs)
    context = format_amounts(context)
    if not context:
        return NO_EVIDENCE
    focus = f" Focus on: {topic}." if topic.strip() else ""
    if file_name.strip():
        focus += (f" The sources are the complete file: exactly {len(sources)} record(s)."
                  " Never write 'at least' for a count.")
    prompt = (
        f"Write a brief of the sources below in at most {max_words} words.{focus}\n"
        "Rules:\n"
        "- Use ONLY the sources. No outside knowledge.\n"
        "- Format: '**Overview**' (1-2 sentences), then '**Key points**' as bullets.\n"
        "- End every factual line with its citation, e.g. [1] or [2][3].\n"
        "- If the sources do not cover the focus, say so instead of guessing.\n"
        "- Amounts are Indian rupees (INR): write them with the ₹ symbol and Indian\n"
        "  digit grouping, e.g. ₹12,00,000. Never use $ or convert currency.\n"
        "- Do not add details the sources lack, e.g. 'per month' for a salary.\n"
        "- If you give a total, list every amount added with its citation.\n\n"
        f"{context}"
    )
    answer = _complete_checked(
        context,
        "You are a precise company-knowledge summarizer.", prompt, 2500
    )
    return _finish(answer, sources)


def build_document(template, topic):
    template = TEMPLATES.get(template.strip().lower(), template)
    if not template.strip() or not topic.strip():
        return "Provide both a template and a topic."
    docs = _search(topic)
    context, sources = _build_context(docs)
    context = format_amounts(context)
    if not context:
        return NO_EVIDENCE
    prompt = (
        f"Fill in the TEMPLATE for: {topic}\n"
        "Rules:\n"
        "- Keep the template's headings, order and layout exactly.\n"
        "- Fill each field ONLY with facts from the sources; cite as [n].\n"
        "- Copy values exactly as written in a source. Never estimate or infer.\n"
        "- Fill a field only if a source states that exact meaning. Do not\n"
        "  stretch a field's name: a department's manager is not an\n"
        "  employee's own manager, and an employee cannot be their own manager.\n"
        "  If the data only hints at it, write 'Not found in knowledge base'.\n"
        "- A total or count is allowed ONLY if the field asks for it and every\n"
        "  record needed is in the sources of the SAME department/topic and\n"
        "  matching meaning (e.g. expenses for expenditure, not salaries). Show\n"
        "  the working, e.g. '2050000 (1200000 + 350000 + 500000) [3][4][5]'.\n"
        "- Every filled field needs a citation; 'Not found' fields need none.\n"
        f"- If a field is not supported by the sources write '{NOT_FOUND}'.\n"
        "- Amounts are Indian rupees (INR): write them with the ₹ symbol and Indian\n"
        "  digit grouping, e.g. ₹12,00,000. Never use $ or convert currency.\n"
        "- Never invent names, numbers or dates. Output only the document.\n\n"
        f"TEMPLATE:\n{template}\n\n{context}"
    )
    answer = _complete_checked(
        context,
        "You are a careful document generator that never adds unsupported facts.",
        prompt,
        3500,
    )
    return _finish(answer, sources)


# ------------------------------------------------------- LangChain tools
@tool
def summarize_knowledge_base(topic: str = "", file_name: str = "",
                             max_words: int = 150) -> str:
    """Summarize company knowledge-base content into a short cited brief.
    Use file_name (e.g. 'employees.json', 'company_leave_policy.pdf') to
    summarize one whole document, or topic (e.g. 'IT department') to
    summarize what the knowledge base says about a subject."""
    try:
        return summarize(topic, file_name, max_words)
    except Exception as error:
        return f"Summarizer failed: {error}"


@tool
def generate_document(template: str, topic: str) -> str:
    """Generate a structured document from company knowledge using a template.
    template: either custom template text (headings/fields to fill) or a
    built-in name: employee_profile, department_brief, policy_summary.
    topic: what the document is about (e.g. 'Rahul' or 'IT department')."""
    try:
        return build_document(template, topic)
    except Exception as error:
        return f"Document generation failed: {error}"


KB_TOOLS = [summarize_knowledge_base, generate_document]


if __name__ == "__main__":
    import sys

    # python -m tools.kb_tools summarize employees.json
    # python -m tools.kb_tools doc department_brief "IT department"
    cmd, *args = sys.argv[1:] or ["help"]
    if cmd == "summarize" and args:
        print(summarize(file_name=args[0]))
    elif cmd == "doc" and len(args) == 2:
        print(build_document(args[0], args[1]))
    else:
        print('Usage: summarize <file_name> | doc <template> "<topic>"')
