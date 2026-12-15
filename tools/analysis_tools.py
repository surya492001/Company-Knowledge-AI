"""Data Analysis and Data Quality Rating tools for the company knowledge base.

Both read the extracted records (data/extracted_documents.json) and use plain
code for every check that can be exact; the LLM is only used for
free-text judgement (a criteria check, or rating a PDF/text document).
"""

import json
import re
import xml.etree.ElementTree as ET
from collections import Counter

from langchain_core.tools import tool

from tools.kb_tools import _build_context, _complete, _finish, _local_docs

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
NUMERIC_FIELDS = ("salary", "amount", "year")
ID_KEYS = ("employee_id", "expense_id", "id")
SEVERITY = {"High": 0, "Medium": 1}


# ---------------------------------------------------------------- helpers
def _empty(v):
    return v is None or (isinstance(v, str) and not v.strip())


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _num_ok(key, v):
    if not _is_num(v):
        return False
    return 1990 <= v <= 2100 if key == "year" else v > 0


def _norm(v):
    return str(v or "").strip().lower()


def _records(docs):
    """Parse JSON/XML record text into dicts; other files stay unparsed."""
    rows = []
    for d in docs:
        name, text, obj = d["file_name"], d["text"], None
        try:
            if name.lower().endswith(".json"):
                obj = json.loads(text)
            elif name.lower().endswith(".xml"):
                root = ET.fromstring(text)
                obj = {c.tag: (c.text or "").strip() for c in root}
        except Exception:
            obj = None
        rows.append({"file": name, "id": d["record_id"], "text": text,
                     "obj": obj if isinstance(obj, dict) else None})
    return rows


# ------------------------------------------------------ rule-based checks
def find_issues(rows):
    issues = []

    def add(sev, r, msg):
        issues.append({"sev": sev, "file": r["file"], "id": r["id"], "msg": msg})

    for r in rows:
        if r["obj"] is None and r["file"].lower().endswith((".json", ".xml")):
            add("High", r, "record could not be parsed")

    by_file = {}
    for r in rows:
        if r["obj"] is not None:
            by_file.setdefault(r["file"], []).append(r)

    for rs in by_file.values():
        all_keys = set().union(*(r["obj"].keys() for r in rs))
        id_key = next((k for k in ID_KEYS if k in all_keys), None)
        id_count = Counter(r["obj"].get(id_key) for r in rs) if id_key else {}
        for r in rs:
            o = r["obj"]
            if id_key and id_count[o.get(id_key)] > 1:
                add("High", r, f"duplicate {id_key} '{o.get(id_key)}'")
            for k in sorted(all_keys - set(o)):
                add("Medium", r, f"missing field '{k}'")
            for k, v in o.items():
                kl = k.lower()
                if _empty(v):
                    add("Medium", r, f"field '{k}' is empty")
                elif kl in NUMERIC_FIELDS and not _num_ok(kl, v):
                    add("High", r, f"'{k}' has an invalid value ({v!r})")
                elif "email" in kl and not EMAIL_RE.match(str(v)):
                    add("Medium", r, f"invalid email {v!r}")

    for rs in by_file.values():
        def toks(o):
            return set(re.findall(r"\w+", json.dumps(
                {k: v for k, v in o.items() if k not in ID_KEYS}, default=str).lower()))
        tk = [toks(r["obj"]) for r in rs]
        for j in range(len(rs)):
            for i in range(j):
                if tk[i] and tk[j] and len(tk[i] & tk[j]) / len(tk[i] | tk[j]) >= 0.8 \
                        and rs[i]["obj"].get(next((k for k in ID_KEYS if k in rs[i]["obj"]), None)) \
                        != rs[j]["obj"].get(next((k for k in ID_KEYS if k in rs[j]["obj"]), None)):
                    add("Medium", rs[j], f"near-duplicate of record {rs[i]['id']}")
                    break
        for k in NUMERIC_FIELDS:
            vals = sorted(r["obj"][k] for r in rs if _is_num(r["obj"].get(k)))
            if len(vals) >= 8:
                q1, q3 = vals[len(vals) // 4], vals[(3 * len(vals)) // 4]
                lo, hi = q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1)
                for r in rs:
                    v = r["obj"].get(k)
                    if _is_num(v) and (v < lo or v > hi):
                        add("Medium", r, f"'{k}' value {v} is a statistical outlier")

    structured = [r for rs in by_file.values() for r in rs]
    emps = {}
    for r in structured:  # first record wins, so a duplicate ID causes no knock-on errors
        if "employee_id" in r["obj"]:
            emps.setdefault(r["obj"]["employee_id"], r)
    depts = {_norm(r["obj"]["name"]): r for r in structured
             if {"name", "manager_id"} <= set(r["obj"])}

    if depts:
        for r in structured:
            o = r["obj"]
            if ("employee_id" in o or "expense_id" in o) and not _empty(o.get("department")) \
                    and _norm(o["department"]) not in depts:
                add("High", r, f"department '{o['department']}' is not in the departments data")
        for dname, r in depts.items():
            o, mid = r["obj"], r["obj"].get("manager_id")
            e = emps.get(mid)
            if emps and e is None:
                add("High", r, f"manager_id '{mid}' has no employee record")
            elif e:
                if _norm(e["obj"].get("name")) != _norm(o.get("manager")):
                    add("High", r, f"manager '{o.get('manager')}' differs from employee "
                                   f"{mid} name '{e['obj'].get('name')}'")
                if _norm(e["obj"].get("department")) != dname:
                    add("Medium", r, f"manager {mid} belongs to department "
                                     f"'{e['obj'].get('department')}', not '{o.get('name')}'")

    domains = {k: str(r["obj"].get("email", "")).split("@")[-1].lower()
               for k, r in emps.items() if "@" in str(r["obj"].get("email", ""))}
    if len(set(domains.values())) > 1:
        main = Counter(domains.values()).most_common(1)[0][0]
        for k, dom in domains.items():
            if dom != main:
                add("Medium", emps[k], f"email domain '{dom}' differs from the usual '{main}'")
    mails = Counter(str(r["obj"].get("email", "")).lower() for r in emps.values()
                    if r["obj"].get("email"))
    for k, r in emps.items():
        if mails[str(r["obj"].get("email", "")).lower()] > 1:
            add("High", r, f"duplicate email {r['obj'].get('email')!r}")

    issues.sort(key=lambda i: (SEVERITY[i["sev"]], i["file"], str(i["id"])))
    return issues


# ------------------------------------------- contradictions (optional, deep)
_NLI = None


def _nli_model():
    global _NLI
    if _NLI is None:
        from sentence_transformers import CrossEncoder
        _NLI = CrossEncoder("cross-encoder/nli-deberta-v3-base")  # contradiction, entailment, neutral
    return _NLI


def _passages(docs):
    out = []
    for d in docs:
        text = d["text"]
        obj = None
        try:
            if d["file_name"].lower().endswith(".json"):
                obj = json.loads(text)
            elif d["file_name"].lower().endswith(".xml"):
                obj = {c.tag: (c.text or "").strip() for c in ET.fromstring(text)}
        except Exception:
            obj = None
        if isinstance(obj, dict):
            out.append((d, ", ".join(f"{k}: {v}" for k, v in obj.items()), True))
        else:
            for p in re.split(r"\n\s*\n|(?<=[.!?])\s+", text):
                if len(p.strip()) >= 40:
                    out.append((d, re.sub(r"\s+", " ", p.strip()), False))
    return out


def find_contradictions(docs, criteria="", k=5, threshold=0.7, nli=None):
    """Nearest passages from OTHER files -> NLI score -> LLM confirms flagged pairs."""
    nli = nli or _nli_model()
    ps = _passages(docs)
    toks = [set(re.findall(r"\w+", t.lower())) for _, t, _s in ps]
    found, seen = [], set()
    for i, (d, t, st) in enumerate(ps):
        sims = sorted(((len(toks[i] & toks[j]) / len(toks[i] | toks[j]), j)
                       for j, (e, _t, es) in enumerate(ps)
                       if e["file_name"] != d["file_name"] and not (st and es)
                       and toks[i] | toks[j]), reverse=True)
        near = [j for s, j in sims[:k] if s > 0.1]
        if not near:
            continue
        probs = nli.predict([(t, ps[j][1]) for j in near], apply_softmax=True)
        for j, p in zip(near, probs):
            key = frozenset((i, j))
            if p[0] <= threshold or key in seen:
                continue
            seen.add(key)
            verdict = _complete(
                "You are a careful data auditor.",
                f"Criteria: {criteria or 'none'}\nA: {t}\nB: {ps[j][1]}\n"
                "Answer YES only if A and B are about the SAME person, record or policy and state "
                "facts that cannot both be true. Different people, departments or records "
                "are NOT contradictions. Otherwise answer NO. Then give one short reason.", 400)
            if verdict.strip().upper().startswith("YES"):
                e = ps[j][0]
                found.append({"sev": "High", "file": d["file_name"], "id": d["record_id"],
                              "msg": f"contradicts {e['file_name']} ({e['record_id']}): "
                                     f"{verdict.strip()[:160]}"})
    return found


def analyze(criteria="", file_name="", deep=False):
    docs = _local_docs("")
    if not docs:
        return "No data found. Click 'Refresh knowledge base' first."
    rows = _records(docs)
    issues = find_issues(rows)
    if deep:
        issues += find_contradictions(docs, criteria)
    scope = file_name.strip().lower()
    if scope:
        issues = [i for i in issues if scope in i["file"].lower()]
        docs = [d for d in docs if scope in d["file_name"].lower()]
        if not docs:
            return f"No document matching '{file_name}' was found."

    out = [f"**Rule-based checks:** {len(rows)} records from "
           f"{len({r['file'] for r in rows})} files"
           + (f" (showing {file_name})" if scope else "") + "."]
    if issues:
        out.append(f"Found {len(issues)} issue(s):")
        out += [f"{n}. [{i['sev']}] {i['file']} ({i['id']}): {i['msg']}"
                for n, i in enumerate(issues, 1)]
    else:
        out.append("No inconsistencies found.")

    if criteria.strip():
        context, sources = _build_context(docs)
        prompt = (
            f"Check the sources against this criteria:\n{criteria.strip()}\n"
            "Rules:\n"
            "- Use ONLY the sources. Do not assume data that is missing.\n"
            "- List each violation as a bullet: what is wrong, then the [n] "
            "citation of the record(s).\n"
            "- If nothing violates the criteria, reply exactly: No violations found.\n"
            "- Amounts are Indian rupees (INR): use the ₹ symbol and Indian digit "
            "grouping. Never use $.\n\n" + context[:24000]
        )
        answer = _complete("You are a careful data auditor.", prompt, 2500)
        result = ("No violations found." if answer.lower().startswith("no violations found")
                  else _finish(answer, sources))
        out.append(f"\n**Criteria check:** {criteria.strip()}\n{result}")
    return "\n".join(out)


# ---------------------------------------------------------- quality rating
WEIGHTS = {"completeness": 0.25, "validity": 0.20, "consistency": 0.20,
           "clarity": 0.15, "uniqueness": 0.10, "timeliness": 0.10}
PENALTY = {"High": 0.2, "Medium": 0.1}


def _flesch(text):
    words = re.findall(r"[A-Za-z']+", text)
    sents = max(1, len(re.findall(r"[.!?]+", text)))
    if not words:
        return 0.0
    syl = sum(max(1, len(re.findall(r"[aeiouy]+", w.lower()))) for w in words)
    return 206.835 - 1.015 * len(words) / sents - 84.6 * syl / len(words)


def _consistency(issues):
    return max(0.0, 1 - sum(PENALTY[i["sev"]] for i in issues))


def final_rating(scores, issues, parsed_ok=True):
    """Weighted 0-1 scores (None = not applicable, weight shared) -> integer 1-10 with caps."""
    used = {k: v for k, v in scores.items() if v is not None}
    raw = sum(WEIGHTS[k] * v for k, v in used.items()) / sum(WEIGHTS[k] for k in used)
    rating = max(1, min(10, round(1 + 9 * raw)))
    if not parsed_ok:
        rating = min(rating, 2)
    if any(i["sev"] == "High" for i in issues):
        rating = min(rating, 6)
    return rating


def _report(file_name, rating, scores, details, issues, note, extra=""):
    lines = [f"**Data quality rating for {file_name}: {rating} / 10**", "",
             "| Dimension | Score (0-10) | Weight | Detail |", "|---|---|---|---|"]
    for k in WEIGHTS:
        if scores.get(k) is None:
            lines.append(f"| {k.capitalize()} | n/a | - | {details.get(k, 'not applicable')} |")
        else:
            lines.append(f"| {k.capitalize()} | {round(scores[k] * 10, 1)} | {WEIGHTS[k]} "
                         f"| {details.get(k, '')} |")
    if rating == 6 and any(i["sev"] == "High" for i in issues):
        lines += ["", "Capped at 6: a high-severity finding exists."]
    if issues:
        lines += ["", "Findings: " + "; ".join(f"{i['id']}: {i['msg']}" for i in issues[:5])
                  + (f" (+{len(issues) - 5} more)" if len(issues) > 5 else "")]
    if extra:
        lines += ["", extra]
    lines += ["", note]
    return "\n".join(lines)


def _rate_structured(file_name, rows, issues):
    objs, n = [r["obj"] for r in rows], len(rows)
    keys = set().union(*objs)
    cells = n * len(keys)
    filled = sum(1 for o in objs for k in keys if not _empty(o.get(k)))
    checks = bad = 0
    bad_notes = []
    for r in rows:
        for k, v in r["obj"].items():
            kl = k.lower()
            if kl in NUMERIC_FIELDS:
                ok = _num_ok(kl, v)
            elif "email" in kl:
                ok = bool(EMAIL_RE.match(str(v)))
            else:
                continue
            checks += 1
            if not ok:
                bad += 1
                bad_notes.append(f"{r['id']}: {k}={v!r}")
    id_key = next((k for k in ID_KEYS if k in keys), None)
    dup_ids = (n - len({o.get(id_key) for o in objs})) if id_key else 0
    dup_recs = n - len({json.dumps(o, sort_keys=True, default=str) for o in objs})
    scores = {
        "completeness": filled / cells if cells else 0,
        "validity": 1 - bad / checks if checks else 1.0,
        "consistency": _consistency(issues),
        "uniqueness": 1 - max(dup_ids, dup_recs) / n,
        "clarity": None, "timeliness": None,
    }
    details = {
        "completeness": f"{filled}/{cells} fields filled",
        "validity": f"{checks - bad}/{checks} number and email checks passed",
        "consistency": f"{len(issues)} finding(s) from the Data Analysis checks",
        "uniqueness": f"{dup_ids} duplicate IDs, {dup_recs} duplicate records",
        "clarity": "not applicable to data records",
        "timeliness": "no last-updated date stored",
    }
    rating = final_rating(scores, issues)
    extra = ("Invalid values: " + "; ".join(bad_notes[:8])) if bad_notes else ""
    return _report(file_name, rating, scores, details, issues,
                   "Method: rule-based. Weights are renormalised over the applicable "
                   "dimensions. It rates the data's structure, not whether values are true.", extra)


def _rate_text(file_name, docs, issues):
    text = "\n\n".join(d["text"] for d in docs).strip()
    if not text:
        scores = {"completeness": 0.0, "consistency": 0.0}
        return _report(file_name, final_rating(scores, issues, parsed_ok=False), scores,
                       {}, issues, "No extractable text, so the rating is capped at 2.")
    paras = [re.sub(r"\s+", " ", p).strip().lower() for p in re.split(r"\n\s*\n", text) if p.strip()]
    uniq = 1 - (len(paras) - len(set(paras))) / len(paras)
    prompt = (
        "Rate this company document from 1 to 10 on two dimensions. completeness: "
        "covers what a reader needs, no key details missing. clarity: unambiguous, "
        "well organised, specific. Anchors: 1-2 unreadable or mostly empty; 3-4 hard "
        "to follow; 5-6 understandable but vague; 7-8 clear, mostly complete; 9-10 "
        "clear, complete, nothing ambiguous. Judge only what is written. Reply with "
        'JSON only: {"completeness":n,"clarity":n,"reason":"one sentence"}'
        "\n\nDOCUMENT:\n" + text[:12000])
    raw = _complete("You are a strict document quality reviewer.", prompt, 1500)
    llm, reason = {}, ""
    m = re.search(r"\{.*\}", raw, re.S)
    if m:
        try:
            data = json.loads(m.group(0))
            llm = {k: (min(10.0, max(1.0, float(data[k]))) - 1) / 9
                   for k in ("completeness", "clarity")}
            reason = str(data.get("reason", ""))
        except Exception:
            llm = {}
    if llm:
        clarity, completeness = llm["clarity"], llm["completeness"]
        c_detail = f"LLM rubric: {round(1 + 9 * clarity, 1):g}/10"
        method = "Method: LLM rubric (completeness, clarity) plus code checks; LLM scores can vary slightly."
    else:
        clarity, completeness = max(0.0, min(_flesch(text), 100.0)) / 100, None
        c_detail = f"Flesch reading ease {_flesch(text):.0f} (LLM unavailable)"
        method = "Method: LLM did not return a usable rating, so reading ease was used for clarity."
    scores = {"completeness": completeness, "validity": None, "consistency": _consistency(issues),
              "clarity": clarity, "uniqueness": uniq, "timeliness": None}
    details = {"completeness": "LLM rubric" if llm else "LLM unavailable",
               "consistency": f"{len(issues)} finding(s)",
               "clarity": c_detail,
               "uniqueness": f"{len(paras) - len(set(paras))} repeated paragraph(s)",
               "validity": "not applicable to text", "timeliness": "no last-updated date stored"}
    return _report(file_name, final_rating(scores, issues), scores, details, issues, method,
                   f"Reason: {reason}" if reason else "")


def rate(file_name=""):
    if not file_name.strip():
        return "Provide a file_name to rate."
    docs = _local_docs(file_name)
    if not docs:
        return f"No document matching '{file_name}' was found."
    name = docs[0]["file_name"]
    docs = [d for d in docs if d["file_name"] == name]
    issues = [i for i in find_issues(_records(_local_docs(""))) if i["file"] == name]
    rows = _records(docs)
    if all(r["obj"] is not None for r in rows):
        return _rate_structured(name, rows, issues)
    return _rate_text(name, docs, issues)


# ------------------------------------------------------- LangChain tools
@tool
def analyze_knowledge_base_data(criteria: str = "", file_name: str = "", deep: bool = False) -> str:
    """Find inconsistencies and errors in the company data: duplicate IDs,
    missing or empty fields, invalid numbers or emails, and mismatches between
    files (e.g. an employee in an unknown department, a manager that does not
    match). Optionally pass criteria in plain words (e.g. 'salary above 100000
    must be a manager') for an extra check, and file_name to focus on one file."""
    try:
        return analyze(criteria, file_name, deep)
    except Exception as error:
        return f"Data analysis failed: {error}"


@tool
def rate_document_quality(file_name: str) -> str:
    """Rate the quality of one knowledge-base file on a scale of 1 to 10, with
    scores for completeness, validity, uniqueness and consistency (data files)
    or completeness, clarity, structure and specificity (text/PDF documents).
    file_name examples: 'expenses.json', 'company_leave_policy.pdf'."""
    try:
        return rate(file_name)
    except Exception as error:
        return f"Quality rating failed: {error}"


ANALYSIS_TOOLS = [analyze_knowledge_base_data, rate_document_quality]


if __name__ == "__main__":
    import sys

    cmd, *args = sys.argv[1:] or ["help"]
    if cmd == "analyze":
        print(analyze(args[0] if args else "", args[1] if len(args) > 1 else "", "--deep" in sys.argv))
    elif cmd == "rate" and args:
        print(rate(args[0]))
    else:
        print('Usage: analyze ["criteria" [file]] | rate <file_name>')
