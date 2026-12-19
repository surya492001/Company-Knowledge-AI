"""Exact answers for factual questions, calculated in code without an LLM.

answer_fact(question) handles expenses, salaries, employees, department
managers, projects and the leave policy. It answers only when it recognises
EVERY word of the question; anything else returns None and the caller falls
back to normal RAG. So an unusual question is never half-understood.
"""

import re

from retrieval.records import (DEPARTMENT_ALIASES, find_departments,
                               load_records, load_texts, record_id)

# Words that never change the meaning of a supported question.
COMMON = set("""what which is are was were the a an of for in to do does did has have had
me i you we our us please tell show give list find get can could would know about how much
many there on at by and be been with from as per each every all any across compare breakdown
company technova solutions total overall sum entire whole combined amount value number count
current currently details detail information info here department departments dept wise s
records record data figure figures exactly exact hi hello""".split())

EXPENSE = set("expense expenses expenditure expenditures spend spends spent spending cost costs".split())
SALARY = set("salary salaries pay paid earn earns earning earnings wage wages compensation".split())
MANAGER = set("manager managers manage manages managed managing head heads lead leads leader boss run runs charge responsible".split())
LEAVE = set("leave leaves holiday holidays vacation carry carried carryover".split())
PEOPLE = set("employee employees staff people person members member headcount work works working".split())
HIGH = set("highest maximum max most top largest biggest".split())
LOW = set("lowest minimum min least smallest".split())
AVERAGE = set("average avg mean".split())
PERIOD = set("annual annually yearly year monthly month".split())
FIELDS = {
    "salary": SALARY,
    "employee_id": {"id", "ids"},
    "email": {"email", "emails", "mail", "contact"},
    "designation": {"role", "roles", "designation", "designations", "position", "title", "job"},
}


# ---------------------------------------------------------------- helpers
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


money = format_indian_currency


def _words(text):
    text = re.sub(r"['’]s\b", "", text.lower())
    return re.findall(r"[a-z0-9]+", text)


def _has_phrase(words, phrase):
    n = len(phrase)
    return n > 0 and any(words[i:i + n] == phrase for i in range(len(words) - n + 1))


def _numeric(records, field):
    return [r for r in records if isinstance(r.get(field), (int, float))
            and not isinstance(r[field], bool) and r[field] >= 0]


def _join(items):
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


class _Answer:
    """Collects numbered sources while the answer text is written."""

    def __init__(self):
        self.sources = []

    def cite(self, file_name, rid):
        for s in self.sources:
            if (s["file_name"], s["record_id"]) == (file_name, rid):
                return f"[SOURCE {s['source_number']}]"
        self.sources.append({"source_number": len(self.sources) + 1,
                             "file_name": file_name, "record_id": rid})
        return f"[SOURCE {len(self.sources)}]"

    def result(self, text):
        return {"answer": text, "sources": self.sources}


class _Question:
    """The question's words plus every department, person and project in it."""

    def __init__(self, text):
        self.list = _words(text)
        self.words = set(self.list)
        self.employees = load_records("employees.json")
        self.departments = load_records("departments.xml")
        self.projects = load_records("projects.json")
        self.expenses = _numeric(load_records("expenses.json"), "amount")

        known = sorted({str(r["department"]) for r in
                        self.employees + self.projects + self.expenses if r.get("department")}
                       | {d["name"] for d in self.departments if d.get("name")})
        self.depts = find_departments(text, known)
        self.entity_words = set()
        for dept in self.depts:
            self.entity_words |= set(_words(dept))
            for alias, name in DEPARTMENT_ALIASES.items():
                if name == dept:
                    self.entity_words |= set(_words(alias))

        self.people = self._find_people()
        self.role_holders = [e for e in self.employees
                             if _has_phrase(self.list, _words(e.get("designation", "")))]
        for e in self.role_holders:
            self.entity_words |= set(_words(e["designation"]))
        self.named_projects = self._find_projects()
        self.years = {int(w) for w in self.words if re.fullmatch(r"(19|20)\d\d", w)}

    def _find_people(self):
        full, partial = [], []
        for e in self.employees:
            name = _words(e.get("name", ""))
            if _has_phrase(self.list, name) or str(e.get("employee_id", "")).lower() in self.words:
                full.append(e)
            elif set(name) & self.words:
                partial.append(e)
        found = full or partial
        for e in found:
            self.entity_words |= set(_words(e["name"])) | {str(e.get("employee_id", "")).lower()}
        return found

    def _find_projects(self):
        found = []
        mentions_project = bool(self.words & {"project", "projects"})
        for p in self.projects:
            name = _words(p.get("project_name", ""))
            hits = (set(name) & self.words) - PEOPLE
            if (str(p.get("id", "")).lower() in self.words or _has_phrase(self.list, name)
                    or len(hits) >= 2 or (mentions_project and hits)):
                found.append(p)
                self.entity_words |= set(name) | {str(p.get("id", "")).lower()}
        return found

    def unknown(self, *vocabularies):
        return self.words - COMMON - self.entity_words - set().union(*vocabularies)

    def in_departments(self, records):
        return [r for r in records if not self.depts or r.get("department") in self.depts]

    def scope(self):
        return f"the {_join(self.depts)} department{'s' * (len(self.depts) > 1)}"


# --------------------------------------------------------------- expenses
def _expenses(q):
    category_words = {w for r in q.expenses for w in _words(str(r.get("category", "")))}
    singular = {w.rstrip("s"): w for w in category_words}
    asked = {singular[w.rstrip("s")] for w in q.words
             if w.rstrip("s") in singular and w not in q.entity_words}
    raw = {w for w in q.words if w.rstrip("s") in singular}
    if q.words & {"many"} or q.unknown(
            EXPENSE, HIGH, LOW, PERIOD, raw, {str(y) for y in q.years},
            {"category", "categories", "money", "it's"}) or len(q.years) > 1:
        return None

    rows = q.in_departments(q.expenses)
    if asked:
        having = lambda test: [r for r in rows if test(
            w in _words(str(r.get("category", ""))) for w in asked)]
        rows = having(all) or having(any)
    if q.years:
        year = next(iter(q.years))
        available = sorted({r.get("year") for r in rows if r.get("year")})
        rows = [r for r in rows if r.get("year") == year]
        if not rows and available:
            return _Answer().result(f"There are no matching expense records for {year}. "
                                    f"Available: {', '.join(map(str, available))}.")
    if not rows:
        where = f" for {q.scope()}" if q.depts else ""
        return _Answer().result(f"I couldn't find matching expense records{where}.")

    out = _Answer()
    cite = lambda r: out.cite("expenses.json", record_id(r) or "Not available")
    years = ", ".join(str(y) for y in sorted({r["year"] for r in rows if r.get("year")}))
    when = f" ({years})" if years else ""
    total = sum(r["amount"] for r in rows)
    groups = {}
    for r in rows:
        groups.setdefault(r.get("department", "Unknown"), []).append(r)

    if q.words & (HIGH | LOW):
        if q.words & HIGH and q.words & LOW:
            return None
        pick, label = (max, "highest") if q.words & HIGH else (min, "lowest")
        if q.words & {"department", "departments", "dept"} and not q.depts:
            name, items = pick(groups.items(), key=lambda g: sum(r["amount"] for r in g[1]))
            return out.result(f"The {name} department has the {label} expenditure{when}: "
                              f"{money(sum(r['amount'] for r in items))}. "
                              + " ".join(cite(r) for r in items))
        r = pick(rows, key=lambda r: r["amount"])
        return out.result(f"The {label} expense{when} is {r.get('category')} "
                          f"({r.get('department')}): {money(r['amount'])}. {cite(r)}")

    if len(rows) == 1 and asked:
        r = rows[0]
        return out.result(f"{money(total)} was spent on {r['category']} "
                          f"({r.get('department')}, {r.get('year')}). {cite(r)}")

    where = q.scope() if q.depts else "all departments"
    lines = [f"The total expenditure for {where}{when} is **{money(total)}**.", ""]
    if len(groups) > 1 and not asked:
        for name, items in groups.items():
            lines.append(f"- {name}: {money(sum(r['amount'] for r in items))} "
                         + " ".join(cite(r) for r in items))
    else:
        for r in rows:
            lines.append(f"- {r.get('category')}: {money(r['amount'])} {cite(r)}")
    if asked:
        lines[0] = f"The total for the matching expenses{when} is **{money(total)}**."
    return out.result("\n".join(lines))


# ----------------------------------------------------------------- people
def _people(q):
    fields = [f for f, vocabulary in FIELDS.items() if q.words & vocabulary]
    targets = q.people or q.role_holders
    if not targets and q.depts and q.words & MANAGER:
        ids = {d.get("manager_id") for d in q.departments if d.get("name") in q.depts}
        targets = [e for e in q.employees if e.get("employee_id") in ids]
    if q.unknown(*FIELDS.values(), PEOPLE, MANAGER, HIGH, LOW, AVERAGE, PERIOD,
                 {"who", "range", "name", "names"}):
        return None
    if q.words & PERIOD and "salary" not in fields:
        return None

    out = _Answer()
    cite = lambda e: out.cite("employees.json", e.get("employee_id", "Not available"))
    note = ("\n\nThe records do not say whether salaries are monthly or yearly."
            if q.words & PERIOD else "")

    def describe(e, wanted):
        parts = {"salary": f"salary {money(e['salary'])}" if _numeric([e], "salary") else "salary not recorded",
                 "employee_id": f"employee ID {e.get('employee_id')}",
                 "email": f"email {e.get('email')}",
                 "designation": f"role {e.get('designation')}",
                 "department": f"{e.get('department')} department"}
        return f"{e['name']}: {', '.join(parts[f] for f in wanted)}. {cite(e)}"

    statistics = [bool(q.words & v) for v in (HIGH, LOW, AVERAGE)]
    if targets:
        if any(statistics) or (q.people and q.words & MANAGER and not q.role_holders):
            return None
        wanted = fields or ["designation", "department", "employee_id", "email"]
        return out.result("\n".join(describe(e, wanted) for e in targets) + note)

    staff = q.in_departments(q.employees)
    if not staff or q.words & MANAGER:
        return None
    where = f" in {q.scope()}" if q.depts else ""

    if fields == ["salary"]:
        paid = _numeric(staff, "salary")
        if not paid or sum(statistics) > 1:
            return None
        by_salary = sorted(paid, key=lambda e: -e["salary"])
        if any(statistics[:2]) or "range" in q.words:
            edge = {by_salary[0]["salary"]} if statistics[0] else {by_salary[-1]["salary"]}
            label = "highest" if statistics[0] else "lowest"
            if "range" in q.words:
                low, high = by_salary[-1], by_salary[0]
                return out.result(f"Salaries{where} range from {money(low['salary'])} ({low['name']}) "
                                  f"to {money(high['salary'])} ({high['name']}). {cite(low)} {cite(high)}{note}")
            holders = [f"{e['name']}, {e.get('designation')} {cite(e)}"
                       for e in by_salary if e["salary"] in edge]
            return out.result(f"The {label} salary{where} is **{money(edge.pop())}**: "
                              f"{'; '.join(holders)}{note}")
        total = sum(e["salary"] for e in paid)
        if statistics[2]:
            if not q.depts and q.words & {"department", "departments", "dept"}:
                groups = {}
                for e in paid:
                    groups.setdefault(e["department"], []).append(e)
                return out.result("\n".join(
                    f"- {d}: average salary {money(sum(e['salary'] for e in es) / len(es))} "
                    + " ".join(cite(e) for e in es) for d, es in groups.items()) + note)
            return out.result(f"The average salary{where} is **{money(total / len(paid))}** "
                              f"({len(paid)} employees). {' '.join(cite(e) for e in paid)}{note}")
        lines = [f"- {describe(e, ['salary'])}" for e in by_salary]
        if q.words & {"total", "sum", "combined", "overall"}:
            lines.insert(0, f"The total of all salaries{where} is **{money(total)}**.\n")
        return out.result("\n".join(lines) + note)

    if any(statistics) or not (q.words & PEOPLE):
        return None
    lines = [f"There {'is 1 employee' if len(staff) == 1 else f'are {len(staff)} employees'}{where}:", ""]
    return out.result("\n".join(lines + [f"- {describe(e, fields or ['designation', 'department'])}"
                                         for e in staff]))


# --------------------------------------------------------------- managers
def _managers(q):
    if q.unknown(MANAGER, PEOPLE, {"who", "name", "names"}):
        return None
    out = _Answer()

    def line(d):
        return (f"{d['manager']} manages the {d['name']} department. "
                + out.cite("departments.xml", d.get("manager_id", "Not available")))

    if q.people:
        lines = []
        for e in q.people:
            own = [d for d in q.departments if d.get("manager_id") == e.get("employee_id")]
            theirs = [d for d in q.departments if d.get("name") == e.get("department")]
            if own:
                lines += [line(d) for d in own]
                lines.append(f"The records do not name a manager above {e['name']}.")
            elif theirs:
                cite = out.cite("employees.json", e.get("employee_id"))
                lines.append(f"{e['name']} works in the {e['department']} department {cite}. "
                             + line(theirs[0]))
        return out.result("\n".join(lines)) if lines else None
    rows = [d for d in q.departments if d.get("manager")
            and (not q.depts or d.get("name") in q.depts)]
    return out.result("\n".join(line(d) for d in rows)) if rows else None


def _department_list(q):
    if q.unknown({"name", "names"}) or q.depts or not q.departments:
        return None
    out = _Answer()
    names = [f"{d['name']} {out.cite('departments.xml', d.get('manager_id'))}" for d in q.departments]
    return out.result(f"There are {len(names)} departments: {_join(names)}.")


# --------------------------------------------------------------- projects
def _projects(q):
    statuses = {"planned": {"planned"}, "completed": {"completed", "finished", "done"},
                "in progress": {"progress", "ongoing", "active"}}
    status_words = set().union(*statuses.values())
    start = {"start", "starts", "started", "starting", "date", "begin", "begins", "when"}
    if q.unknown(MANAGER, HIGH, LOW, status_words, start, {"project", "projects", "budget",
                 "budgets", "status", "who", "name", "names", "its"}):
        return None
    if "when" in q.words and q.words & status_words:
        return None  # completion dates are not in the data

    out = _Answer()
    cite = lambda p: out.cite("projects.json", p.get("id", "Not available"))
    rows = q.named_projects or q.in_departments(q.projects)
    if q.people:
        names = {e["name"] for e in q.people}
        rows = [p for p in rows if p.get("project_manager") in names]
    asked_status = {s for s, vocabulary in statuses.items() if q.words & vocabulary}
    if asked_status and not q.named_projects:
        rows = [p for p in rows if str(p.get("status", "")).lower() in asked_status]
    if not rows:
        return out.result("No projects in the company records match that.")

    if q.words & (HIGH | LOW):
        rows = _numeric(rows, "budget")
        if not rows or "budget" not in q.words or (q.words & HIGH and q.words & LOW):
            return None
        pick, label = (max, "highest") if q.words & HIGH else (min, "lowest")
        p = pick(rows, key=lambda p: p["budget"])
        return out.result(f"{p['project_name']} has the {label} project budget: "
                          f"{money(p['budget'])}. {cite(p)}")

    wanted = [name for name, hit in (
        ("manager", q.words & MANAGER and not q.people), ("status", "status" in q.words or asked_status),
        ("budget", q.words & {"budget", "budgets"}), ("start", q.words & start)) if hit]
    lines = []
    for p in rows:
        parts = {"manager": f"managed by {p.get('project_manager')}",
                 "status": f"status {p.get('status')}",
                 "budget": f"budget {money(p['budget'])}" if _numeric([p], "budget") else "budget not recorded",
                 "start": f"start date {p.get('start_date')}"}
        shown = ", ".join(parts[w] for w in wanted or parts)
        lines.append(f"{p['project_name']} ({p.get('id')}, {p.get('department')}): {shown}. {cite(p)}")
    if len(rows) > 1:
        lines = [f"- {line}" for line in lines]
        heading = f"{len(rows)} projects:"
        if "budget" in wanted:
            heading = ("Total project budget: "
                       f"**{money(sum(p['budget'] for p in _numeric(rows, 'budget')))}** ({len(rows)} projects)")
        lines = [heading, ""] + lines
    return out.result("\n".join(lines))


# ------------------------------------------------------------------ leave
def _leave(q):
    """Quote the matching section(s) of the leave policy word for word."""
    topics = {"carry": {"carry", "carried", "carryover", "forward", "unused"},
              "sick": {"sick"}, "holiday": {"holiday", "holidays", "public"},
              "approv": {"approval", "approve", "approves", "approved", "request", "requests"},
              "annual": {"annual", "vacation", "yearly"}}
    other = set("""day days paid entitled entitlement entitlements policy policies take allowed
        allow eligible receive available maximum max full time employee employees staff my year
        years calendar next following i per rule rules who""".split())
    if q.people or q.unknown(LEAVE, other, *topics.values(),
                             {w for w in q.words if w.isdigit() and not q.years}):
        return None
    asked = [t for t, vocabulary in topics.items() if q.words & vocabulary]
    if "carry" in asked:  # "carry forward annual leave" is one topic
        asked = [t for t in asked if t != "annual"]

    sections, file_name = [], None
    for name, text in load_texts("leave_policy"):
        found = re.findall(r"^\d+\.\s+(.+)\n((?:(?!\d+\.\s).+\n?)+)", text, flags=re.M)
        sections += [(title.strip(), " ".join(body.split())) for title, body in found]
        file_name = name
    chosen = [(t, b) for t, b in sections
              if not asked or any(a in t.lower() for a in asked)]
    if not chosen or any(not any(a in t.lower() for t, _ in sections) for a in asked):
        return None
    out = _Answer()
    if len(chosen) == 1:
        return out.result(f"{chosen[0][1]} {out.cite(file_name, chosen[0][0])}")
    return out.result("\n".join(f"- **{t}:** {b} {out.cite(file_name, t)}" for t, b in chosen))


# ------------------------------------------------------------ entry point
def answer_fact(question):
    """{"answer", "sources"} for a fully understood question, otherwise None."""
    q = _Question(question)
    if not q.words:
        return None

    known_ids = {str(record_id(r)).lower() for r in q.employees + q.projects + q.expenses}
    missing = [w for w in q.list if re.fullmatch(r"(emp|prj)\d+", w) and w not in known_ids]
    if missing:
        return _Answer().result(f"There is no record with ID {missing[0].upper()} "
                                "in the company documents.")
    unknown_dept = re.search(r"\b(\w+) (?:department|dept)\b", question.lower())
    if unknown_dept and q.departments and q.words & (EXPENSE | SALARY | MANAGER | PEOPLE):
        name = unknown_dept.group(1)
        left = q.unknown(EXPENSE, SALARY, MANAGER, PEOPLE, PERIOD, HIGH, LOW, AVERAGE, {"who"})
        if left == {name}:
            return _Answer().result(f"There is no {name.title()} department in the company "
                                    f"records. Departments: {_join([d['name'] for d in q.departments])}.")

    if q.words & LEAVE:
        return _leave(q)
    if q.words & {"project", "projects"} or q.named_projects:
        return _projects(q)
    if q.words & EXPENSE:
        return _expenses(q)
    if q.words & {"budget", "budgets"}:
        return _projects(q)  # the only budgets in the data are project budgets
    if any(q.words & vocabulary for vocabulary in FIELDS.values()):
        return _people(q)
    if q.words & MANAGER:
        return _managers(q)
    if q.people or q.role_holders or q.words & PEOPLE:
        return _people(q)
    if "departments" in q.words:
        return _department_list(q)
    return None


# ------------------------------------------------- amounts in LLM answers
def format_amounts(text):
    """Write record amounts as ₹1,40,000 so an LLM copies, not converts, them."""
    return re.sub(r'("(?:salary|amount|budget)":\s*)(\d+)(?:\.0+)?(?=\s*[,}\n])',
                  lambda m: f'{m.group(1)}"{money(int(m.group(2)))}"', text)


def misplaced_amounts(answer, context):
    """Amounts in the answer that are a source amount with digits added or lost,
    e.g. ₹14,00,000 for ₹1,40,000."""
    def amounts(text):
        return {int(a.replace(",", "")) for a in re.findall(r"₹\s*(\d[\d,]*)", text)}

    real = amounts(context)
    return sorted(a for a in amounts(answer) - real
                  if any(a == r * 10 ** k or a * 10 ** k == r for r in real for k in (1, 2, 3)))
