"""Data Visualization tool for the company knowledge base.

Reads the same extracted records as the analysis tools
(data/extracted_documents.json, the copy ingested from Google Drive). Every
number is calculated in plain code; no LLM is involved.

A chart "spec" is a plain dict: {chart, title, x_title, y_title, rows, skipped},
where rows is a list of {"label": str, "value": number}.
"""

import re

from langchain_core.tools import tool

from retrieval.records import find_departments
from retrieval.structured_query import format_indian_currency
from tools.analysis_tools import _num_ok, _records
from tools.kb_tools import _local_docs

SOURCE = "data/extracted_documents.json (ingested from Google Drive)"

# key: (menu label, file, group-by field, value field, aggregation, axis titles)
CHARTS = {
    "expenses_by_department": ("Expenses by department", "expenses.json",
                               "department", "amount", "sum", ("Department", "Amount")),
    "expenses_by_category": ("Expenses by category", "expenses.json",
                             "category", "amount", "sum", ("Category", "Amount")),
    "salaries_by_employee": ("Salaries by employee", "employees.json",
                             "name", "salary", "each", ("Employee", "Salary")),
    "average_salary_by_department": ("Average salary by department", "employees.json",
                                     "department", "salary", "mean",
                                     ("Department", "Average salary")),
    "projects_by_status": ("Projects by status", "projects.json",
                           "status", None, "count", ("Status", "Projects")),
    "projects_by_budget": ("Projects by budget", "projects.json",
                           "project_name", "budget", "each", ("Project", "Budget")),
}
ID_FIELDS = ("expense_id", "employee_id", "id")
HELP = ("I can't match that to a chart. Available charts: "
        + ", ".join(c[0].lower() for c in CHARTS.values())
        + ". Example: 'show IT expenses' or 'average salary by department'.")


# ------------------------------------------------------------------- data
def _load(file_name):
    """Parsed records of one file, keeping the first of any repeated ID."""
    rows, seen = [], set()
    for r in _records(_local_docs(file_name)):
        if r["obj"] is None:
            continue
        rid = next((r["obj"][k] for k in ID_FIELDS if r["obj"].get(k)), None)
        if rid is not None and rid in seen:
            continue
        seen.add(rid)
        rows.append(r["obj"])
    return rows


def departments():
    """Every department name used in the data, sorted."""
    names = {str(o["department"]).strip()
             for f in ("employees.json", "expenses.json", "projects.json")
             for o in _load(f) if o.get("department")}
    return sorted(names)


def build_chart(chart, department="", year=None):
    """Return the spec for one chart. department: a name or a list of names.
    year applies to expenses only. Raises ValueError when nothing matches."""
    if chart not in CHARTS:
        raise ValueError(f"Unknown chart '{chart}'.")
    label, file_name, group, field, how, (x_title, y_title) = CHARTS[chart]
    wanted = [department] if isinstance(department, str) else list(department)
    wanted = [d for d in wanted if d]
    lowered = {d.lower() for d in wanted}

    objs = _load(file_name)
    if lowered:
        objs = [o for o in objs
                if str(o.get("department", "")).strip().lower() in lowered]
    if year and file_name == "expenses.json":
        objs = [o for o in objs if str(o.get("year")) == str(year)]

    scope = [", ".join(wanted)] if wanted else []
    if file_name == "expenses.json":
        years = sorted({str(o["year"]) for o in objs if o.get("year")})
        scope.append(str(year) if year else ", ".join(years))
    scope = ", ".join(s for s in scope if s)
    title = f"{label} ({scope})" if scope else label

    usable = [o for o in objs if o.get(group)
              and (field is None or _num_ok(field, o.get(field)))]
    if not usable:
        raise ValueError(f"No data found for: {title}.")

    if how == "each":
        names = [str(o[group]) for o in usable]
        rows = [{"label": n if names.count(n) == 1 else
                 f"{n} ({next((o[k] for k in ID_FIELDS if o.get(k)), i + 1)})",
                 "value": o[field]}
                for i, (n, o) in enumerate(zip(names, usable))]
    else:
        groups = {}
        for o in usable:
            groups.setdefault(str(o[group]).strip(), []).append(o[field] if field else 1)
        rows = [{"label": k, "value": sum(v) / len(v) if how == "mean" else sum(v)}
                for k, v in groups.items()]
    rows.sort(key=lambda r: -r["value"])
    return {"chart": chart, "title": title, "x_title": x_title,
            "y_title": y_title, "rows": rows, "file": file_name,
            "skipped": len(objs) - len(usable)}


# -------------------------------------------------------- request matching
def parse_request(request):
    """Map a plain request to (chart, departments, year); chart None = no match."""
    text = request.lower()
    depts = find_departments(request, departments())
    named = re.search(r"\b(?:for|in|of) (?:the )?(\w+) (?:department|dept)\b", text)
    if named and not depts and named.group(1) not in ("each", "every", "all", "any"):
        raise ValueError(f"No department called '{named.group(1)}' in the data.")
    match = re.search(r"\b(?:19|20)\d{2}\b", text)
    year = int(match.group()) if match else None

    chart = None
    if re.search(r"\b(salar|pay\b|paid|earn|wage)", text):
        average = re.search(r"\b(average|avg|mean)\b", text)
        by_dept = "department" in text and not depts
        chart = ("average_salary_by_department"
                 if average or by_dept or len(depts) > 1 else "salaries_by_employee")
    elif re.search(r"\b(expen|spen[dt]|cost)", text):
        # One department is a single bar, so break it down by category instead.
        chart = ("expenses_by_category" if "categor" in text or len(depts) == 1
                 else "expenses_by_department")
    elif re.search(r"\bbudget", text):
        chart = "projects_by_budget"
    elif re.search(r"\bproject", text):
        chart = "projects_by_status"
    return chart, depts, year


# ----------------------------------------------------------------- output
def format_value(value):
    return format_indian_currency(value).lstrip("₹")


def describe(spec):
    """Short text version of a chart, including where its data came from."""
    lines = [f"**{spec['title']}**", ""]
    lines += [f"- {r['label']}: {format_value(r['value'])}" for r in spec["rows"]]
    if spec["chart"].startswith("expenses") and len(spec["rows"]) > 1:
        lines.append(f"- Total: {format_value(sum(r['value'] for r in spec['rows']))}")
    if spec["skipped"]:
        lines += ["", f"{spec['skipped']} record(s) skipped: missing or invalid values."]
    lines += ["", f"Source: {spec['file']}, from {SOURCE}"]
    return "\n".join(lines)


def visualize(request):
    """Return (description, spec) for a plain request; spec is None if no chart."""
    try:
        chart, depts, year = parse_request(request)
        if chart is None:
            return HELP, None
        spec = build_chart(chart, depts, year)
    except ValueError as error:
        return str(error), None
    text = describe(spec)
    if year and spec["file"] != "expenses.json":
        text += f"\n\nNote: only expenses can be filtered by year, so {year} was ignored."
    return text, spec


def to_altair(spec):
    """Horizontal bar chart with value labels, styled for the dark theme."""
    import altair as alt
    import pandas as pd

    data = pd.DataFrame(spec["rows"])
    data["text"] = data["value"].map(format_value)
    base = alt.Chart(data).encode(
        y=alt.Y("label:N", sort=None, title=None,
                axis=alt.Axis(labelLimit=220, ticks=False, domain=False)),
        x=alt.X("value:Q", title=spec["y_title"],
                scale=alt.Scale(domain=[0, max(data["value"]) * 1.2]),
                axis=alt.Axis(format="~s" if max(data["value"]) >= 1000 else "d",
                              tickMinStep=1, tickCount=5)),
        tooltip=[alt.Tooltip("label:N", title=spec["x_title"]),
                 alt.Tooltip("text:N", title=spec["y_title"])],
    )
    bars = base.mark_bar(color="#3b82f6", cornerRadiusEnd=4, size=24)
    labels = base.mark_text(align="left", dx=6, color="#f8fafc").encode(text="text:N")
    return (
        (bars + labels)
        .properties(title=spec["title"], height=90 + 42 * len(data))
        .configure(background="transparent")
        .configure_view(strokeWidth=0)
        .configure_title(color="#f8fafc", anchor="start", fontSize=15)
        .configure_axis(labelColor="#cbd5e1", titleColor="#94a3b8",
                        gridColor="#1e293b", labelFontSize=12)
    )


# --------------------------------------------------------- LangChain tool
@tool(response_format="content_and_artifact")
def visualize_knowledge_base_data(request: str):
    """Draw a chart from the company data. Use for any request to show, plot,
    chart, graph, visualize or compare figures. Charts: expenses by department
    or category, salaries by employee, average salary by department, projects
    by status or budget. Pass the user's request in plain words, keeping
    department names and years, e.g. 'show IT expenses' or 'salaries by
    department'. The chart is displayed to the user automatically."""
    try:
        return visualize(request)
    except Exception as error:
        return f"Visualization failed: {error}", None


VIZ_TOOLS = [visualize_knowledge_base_data]


if __name__ == "__main__":
    import sys

    print(visualize(" ".join(sys.argv[1:]))[0])
