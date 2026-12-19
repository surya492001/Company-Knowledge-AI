"""Offline tests: python -m unittest test_viz_tools -v  (no API keys)."""
import json
import unittest
from unittest.mock import patch

from tools import viz_tools as vt


def doc(file, rid, obj):
    return {"file_name": file, "record_id": rid, "text": json.dumps(obj)}


def emp(i, name, dept, salary):
    return doc("employees.json", i, {"employee_id": i, "name": name,
                                     "department": dept, "salary": salary})


def exp(i, dept, cat, amount, year=2025):
    return doc("expenses.json", i, {"expense_id": i, "department": dept,
                                    "category": cat, "amount": amount, "year": year})


def proj(i, name, dept, status, budget):
    return doc("projects.json", i, {"id": i, "project_name": name, "department": dept,
                                    "status": status, "budget": budget})


DOCS = [emp("E1", "Priya", "IT", 140000), emp("E2", "Rahul", "IT", 100000),
        emp("E3", "Karan", "HR", 110000),
        exp("X1", "IT", "Cloud", 1200000), exp("X2", "IT", "Hardware", 500000),
        exp("X3", "HR", "Recruitment", 100000), exp("X4", "IT", "Cloud", 300000, 2024),
        proj("P1", "Portal", "IT", "Planned", 900000),
        proj("P2", "Payroll", "Finance", "Completed", 450000),
        proj("P3", "Onboarding", "HR", "Planned", 200000)]


class VizTests(unittest.TestCase):
    docs = DOCS

    def setUp(self):
        p = patch.object(vt, "_local_docs", side_effect=lambda f: [
            d for d in self.docs if d["file_name"] == f])
        p.start()
        self.addCleanup(p.stop)

    def values(self, *args):
        return {r["label"]: r["value"] for r in vt.build_chart(*args)["rows"]}

    def test_chart_values(self):
        self.assertEqual(self.values("expenses_by_department"), {"IT": 2000000, "HR": 100000})
        self.assertEqual(self.values("expenses_by_category", "IT", 2025),
                         {"Cloud": 1200000, "Hardware": 500000})
        self.assertEqual(self.values("salaries_by_employee", "IT"),
                         {"Priya": 140000, "Rahul": 100000})
        self.assertEqual(self.values("average_salary_by_department"),
                         {"IT": 120000, "HR": 110000})
        self.assertEqual(self.values("projects_by_status"), {"Planned": 2, "Completed": 1})
        self.assertEqual(self.values("projects_by_budget")["Portal"], 900000)

    def test_request_mapping(self):
        cases = {
            "show IT expenses": ("expenses_by_category", ["IT"], None),
            "show it expenses for 2025": ("expenses_by_category", ["IT"], 2025),
            "expenses by department": ("expenses_by_department", [], None),
            "chart it by department, the expenses": ("expenses_by_department", [], None),
            "compare IT and HR spending": ("expenses_by_department", ["HR", "IT"], None),
            "expenses by category": ("expenses_by_category", [], None),
            "salaries by department": ("average_salary_by_department", [], None),
            "salaries in the IT department": ("salaries_by_employee", ["IT"], None),
            "show salaries": ("salaries_by_employee", [], None),
            "projects by status": ("projects_by_status", [], None),
            "project budgets": ("projects_by_budget", [], None),
            "what is the weather": (None, [], None),
        }
        for request, expected in cases.items():
            with self.subTest(request):
                self.assertEqual(vt.parse_request(request), expected)

    def test_no_chart_cases(self):
        for request, text in (("hello", "Available charts"),
                              ("expenses for the Legal department", "No department called 'legal'"),
                              ("expenses in 1999", "No data found")):
            with self.subTest(request):
                out, spec = vt.visualize(request)
                self.assertIsNone(spec)
                self.assertIn(text, out)

    def test_bad_and_duplicate_records(self):
        self.docs = DOCS + [exp("X5", "HR", "Bad", "oops"), exp("X1", "IT", "Cloud", 1200000)]
        spec = vt.build_chart("expenses_by_department")
        self.assertEqual(spec["skipped"], 1)
        self.assertEqual(spec["rows"][0]["value"], 2000000)
        self.assertIn("1 record(s) skipped", vt.describe(spec))

    def test_same_name_employees_stay_separate(self):
        self.docs = DOCS + [emp("E9", "Priya", "HR", 50000)]
        self.assertEqual(len(self.values("salaries_by_employee")), 4)

    def test_description_names_source_and_total(self):
        out, _ = vt.visualize("show IT expenses 2025")
        self.assertIn("extracted_documents.json", out)
        self.assertIn("Total: 17,00,000", out)

    def test_agent_tool_returns_text_and_chart(self):
        msg = vt.visualize_knowledge_base_data.invoke(
            {"type": "tool_call", "id": "1", "name": "visualize_knowledge_base_data",
             "args": {"request": "show IT expenses"}})
        self.assertIn("Hardware", msg.content)
        self.assertEqual(msg.artifact["chart"], "expenses_by_category")

    def test_every_chart_renders(self):
        for chart in vt.CHARTS:
            with self.subTest(chart):
                self.assertIn("layer", vt.to_altair(vt.build_chart(chart)).to_dict())


if __name__ == "__main__":
    unittest.main()
