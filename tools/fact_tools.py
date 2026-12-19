"""Exact company facts for the agent: the same lookup the chatbot uses."""

from langchain_core.tools import tool

from retrieval.structured_query import answer_fact

NO_EXACT_ANSWER = "No exact record lookup matches this question. Use another tool."


@tool(response_format="content_and_artifact")
def lookup_company_fact(question: str):
    """Exact answer to one factual question about expenses and totals,
    salaries, employees (role, email, ID), department managers, projects
    (manager, status, budget) or leave days. Try this first for any such
    question. Pass the user's question unchanged."""
    try:
        result = answer_fact(question)
    except Exception as error:
        return f"Lookup failed: {error}", None
    if result is None:
        return NO_EXACT_ANSWER, None
    lines = [f"[SOURCE {s['source_number']}] {s['file_name']} (record: {s['record_id']})"
             for s in result["sources"]]
    text = result["answer"] + ("\n\nSources:\n" + "\n".join(f"- {l}" for l in lines) if lines else "")
    return text, text


FACT_TOOLS = [lookup_company_fact]
