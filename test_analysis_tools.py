"""Offline tests: python -m unittest test_analysis_tools -v  (no API keys)."""
import json
import unittest
from unittest.mock import patch

from tools import analysis_tools as at


def doc(file, rid, obj):
    text = obj if isinstance(obj, str) else json.dumps(obj, indent=2)
    return {"file_name": file, "record_id": rid, "text": text}


EMP = lambda i, n, d, s=90000, e=None: doc(
    "employees.json", i, {"employee_id": i, "name": n, "department": d,
                          "salary": s, "email": e or f"{n.lower()}@technova.com"})
DEPT = lambda n, m, mid: doc(
    "departments.xml", mid,
    f"<department><name>{n}</name><manager>{m}</manager><manager_id>{mid}</manager_id></department>")
EXP = lambda i, d, a, y=2025: doc("expenses.json", i, {"expense_id": i, "department": d,
                                                       "year": y, "amount": a})
CLEAN = [EMP("EMP1", "Priya", "IT"), EMP("EMP2", "Ananya", "Finance"),
         DEPT("IT", "Priya", "EMP1"), DEPT("Finance", "Ananya", "EMP2"),
         EXP("EXP1", "IT", 1000), EXP("EXP2", "Finance", 500)]


def run(docs, fn, *a):
    with patch.object(at, "_local_docs", side_effect=lambda f: [d for d in docs if f.lower() in d["file_name"].lower()]):
        return fn(*a)


class AnalysisTests(unittest.TestCase):
    def test_clean_data_has_no_issues(self):
        self.assertIn("No inconsistencies found", run(CLEAN, at.analyze))

    def test_detects_injected_errors(self):
        bad = CLEAN + [EMP("EMP1", "Dup", "Sales"), EMP("EMP3", "Odd", "IT", e="odd@other.com"),
                       EXP("EXP3", "Legal", -5),
                       DEPT("HR", "Ghost", "EMP99")]
        out = run(bad, at.analyze)
        for expected in ("duplicate employee_id 'EMP1'", "department 'Sales' is not in",
                         "department 'Legal' is not in", "email domain 'other.com' differs", "'amount' has an invalid value (-5)",
                         "manager_id 'EMP99' has no employee record",
                         "email domain 'other.com' differs"):
            self.assertIn(expected, out)

    def test_manager_name_mismatch(self):
        out = run([EMP("EMP1", "Priya", "IT"), DEPT("IT", "Someone Else", "EMP1")], at.analyze)
        self.assertIn("differs from employee EMP1 name 'Priya'", out)

    def test_file_filter(self):
        bad = CLEAN + [EXP("EXP3", "Legal", 10)]
        out = run(bad, at.analyze, "", "employees.json")
        self.assertNotIn("EXP3", out)

    def test_criteria_no_violation_and_violation(self):
        with patch.object(at, "_complete", return_value="No violations found."):
            self.assertIn("No violations found.", run(CLEAN, at.analyze, "salary below 100000"))
        with patch.object(at, "_complete", return_value="Priya earns too much. [1]"):
            out = run(CLEAN, at.analyze, "salary below 10")
        self.assertIn("Sources:", out)


class ContradictionScopeTests(unittest.TestCase):
    def test_two_structured_records_are_never_compared(self):
        class Always:
            def predict(self, pairs, apply_softmax=True):
                return [[0.99, 0.0, 0.01] for _ in pairs]
        a = doc("employees.json", "EMP1", {"employee_id": "EMP1", "name": "Priya", "department": "IT"})
        b = doc("departments.xml", "EMP3", "<department><name>HR</name><manager>Karan</manager></department>")
        with patch.object(at, "_complete", return_value="YES, differ"):
            self.assertEqual(at.find_contradictions([a, b], nli=Always()), [])


class ExtraAnalysisTests(unittest.TestCase):
    def test_near_duplicate_and_outlier(self):
        e = [doc("expenses.json", f"EXP{i}", {"expense_id": f"EXP{i}", "department": "IT",
                                              "year": 2025, "amount": 1000 + i}) for i in range(9)]
        e.append(doc("expenses.json", "EXP99", {"expense_id": "EXP99", "department": "IT",
                                                "year": 2025, "amount": 9000000}))
        out = run(CLEAN + e, at.analyze)
        self.assertIn("statistical outlier", out)
        dup = CLEAN + [EXP("EXP7", "IT", 1000)]
        self.assertIn("near-duplicate of record EXP1", run(dup, at.analyze))

    def test_deep_contradiction(self):
        class FakeNLI:
            def predict(self, pairs, apply_softmax=True):
                return [[0.95, 0.03, 0.02] if ("20 days" in a) != ("20 days" in b) else [0.1, 0.8, 0.1]
                        for a, b in pairs]
        pdf = doc("policy.pdf", "record-1", "Employees get 20 days of annual leave every year in total.")
        js = doc("leave.json", "L1", {"id": "L1", "note": "Employees get 18 days of annual leave every year"})
        with patch.object(at, "_complete", return_value="YES, 20 vs 18 days"):
            found = at.find_contradictions([pdf, js], nli=FakeNLI())
        self.assertTrue(found and found[0]["sev"] == "High")
        with patch.object(at, "_complete", return_value="NO"):
            self.assertEqual(at.find_contradictions([pdf, js], nli=FakeNLI()), [])


def score(out):
    return int(out.split(": ")[1].split(" /")[0])


class RatingTests(unittest.TestCase):
    def test_clean_file_scores_ten(self):
        self.assertEqual(score(run(CLEAN, at.rate, "expenses.json")), 10)

    def test_rating_falls_as_file_degrades(self):
        good = [EXP("EXP1", "IT", 1000), EXP("EXP2", "Finance", 500)] + CLEAN[:4]
        s0 = score(run(good, at.rate, "expenses.json"))
        missing = good + [doc("expenses.json", "EXP3", {"expense_id": "EXP3", "department": "IT"})]
        s1 = score(run(missing, at.rate, "expenses.json"))
        invalid = missing + [EXP("EXP4", "IT", -5)]
        s2 = score(run(invalid, at.rate, "expenses.json"))
        self.assertTrue(s0 > s1 > s2, (s0, s1, s2))

    def test_high_finding_caps_at_six_and_lists_invalid(self):
        out = run(CLEAN + [EXP("EXP9", "IT", -5)], at.rate, "expenses.json")
        self.assertLessEqual(score(out), 6)
        self.assertIn("EXP9: amount=-5", out)

    def test_final_rating_math_and_caps(self):
        full = {k: 1.0 for k in at.WEIGHTS}
        self.assertEqual(at.final_rating(full, []), 10)
        self.assertEqual(at.final_rating({k: 0.0 for k in at.WEIGHTS}, []), 1)
        self.assertEqual(at.final_rating(full, [], parsed_ok=False), 2)
        self.assertEqual(at.final_rating(full, [{"sev": "High"}]), 6)
        half = {"completeness": 0.5, "validity": None, "consistency": 0.5, "clarity": None,
                "uniqueness": 0.5, "timeliness": None}
        self.assertEqual(at.final_rating(half, []), 6)  # 1 + 9*0.5 = 5.5 -> 6

    def test_text_document_llm_and_clamp(self):
        pdf = [doc("policy.pdf", "record-1", "Leave policy text. Employees get leave.")]
        reply = '{"completeness":12,"clarity":8,"reason":"clear"}'
        with patch.object(at, "_complete", return_value=reply):
            out = run(pdf, at.rate, "policy.pdf")
        self.assertIn("| Completeness | 10.0 |", out)
        self.assertIn("Reason: clear", out)

    def test_text_fallback_and_empty_text(self):
        with patch.object(at, "_complete", return_value="no json"):
            out = run([doc("a.pdf", "r", "Short plain text. Easy to read now.")], at.rate, "a.pdf")
        self.assertIn("Flesch", out)
        self.assertLessEqual(score(run([doc("b.pdf", "r", "  ")], at.rate, "b.pdf")), 2)

    def test_missing_file_and_registration(self):
        self.assertIn("No document matching", run(CLEAN, at.rate, "zzz"))
        self.assertIn("Provide a file_name", at.rate(""))
        self.assertEqual({t.name for t in at.ANALYSIS_TOOLS},
                         {"analyze_knowledge_base_data", "rate_document_quality"})


if __name__ == "__main__":
    unittest.main()
