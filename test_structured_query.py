"""Offline tests: python -m unittest test_structured_query -v  (no API keys)."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from retrieval import records
from retrieval.structured_query import answer_fact

POLICY = ("Leave Policy\n1. Annual Leave\nEvery full-time employee is entitled to 20 days of "
          "annual paid leave per calendar year.\n2. Sick Leave\nEmployees are entitled to 10 days of\n"
          "paid sick leave per calendar year.\n3. Carry Forward\nA maximum of 5 unused annual leave "
          "days may be carried forward to the following calendar year.")


def emp(i, name, dept, role, salary):
    return {"employee_id": i, "name": name, "department": dept, "designation": role,
            "salary": salary, "email": f"{name.split()[0].lower()}@technova.com"}


def exp(i, dept, category, amount):
    return {"expense_id": i, "department": dept, "category": category, "amount": amount, "year": 2025}


EMPLOYEES = [emp("EMP1001", "Priya Sharma", "IT", "IT Manager", 140000),
             emp("EMP1024", "Rahul Nair", "IT", "Software Engineer", 95000),
             emp("EMP2001", "Ananya Rao", "Finance", "Finance Manager", 125000),
             emp("EMP2002", "Meera Iyer", "Finance", "Accountant", 75000),
             emp("EMP3001", "Karan Mehta", "HR", "HR Manager", 110000)]
EXPENSES = [exp("EXP001", "IT", "Cloud Infrastructure", 1200000),
            exp("EXP002", "IT", "Software Licenses", 350000),
            exp("EXP003", "IT", "Hardware", 500000),
            exp("EXP004", "Finance", "Accounting Software", 150000),
            exp("EXP005", "HR", "Recruitment", 100000)]
PROJECTS = [{"id": "PRJ001", "project_name": "Customer Portal Revamp", "department": "IT",
             "project_manager": "Priya Sharma", "status": "In Progress",
             "start_date": "2026-01-15", "budget": 900000},
            {"id": "PRJ003", "project_name": "Employee Onboarding Program", "department": "HR",
             "project_manager": "Karan Mehta", "status": "Planned",
             "start_date": "2026-03-10", "budget": 200000}]
DEPARTMENTS = [("IT", "Priya Sharma", "EMP1001"), ("Finance", "Ananya Rao", "EMP2001"),
               ("HR", "Karan Mehta", "EMP3001")]


def extracted():
    doc = lambda f, text: {"text": text, "metadata": {"file_name": f}}
    out = [doc(f, json.dumps(r)) for f, rows in (
        ("employees.json", EMPLOYEES), ("expenses.json", EXPENSES), ("projects.json", PROJECTS))
        for r in rows]
    out += [doc("departments.xml", f"<department><name>{n}</name><manager>{m}</manager>"
                f"<manager_id>{i}</manager_id></department>") for n, m, i in DEPARTMENTS]
    return out + [doc("company_leave_policy.pdf", POLICY)]


# expected text -> wordings that must all give it
CASES = {
    "₹20,50,000": ["What is the total IT expenditure?", "What is the annual IT expenditure?",
                   "how much does IT spend", "how much does it spend", "IT expenses in 2025",
                   "information technology expenses", "it department expenses",
                   "How much was spent by the IT department?", "show IT expenses",
                   "Which department spent the most?"],
    "₹1,50,000": ["expenditure of Finance", "finance department costs", "What did Finance spend?",
                  "How much was spent on accounting software?"],
    "₹1,00,000": ["HR expenses", "human resources spending", "recruitment cost",
                  "What is the lowest expense?"],
    "₹23,00,000": ["total company expenses", "What is the overall company expenditure?",
                   "expenses by department", "How much did the company spend in 2025?"],
    "₹5,00,000": ["How much was spent on IT hardware?", "hardware cost"],
    "₹1,40,000": ["What is the salary of Priya Sharma?", "Priya's salary", "how much does Priya earn",
                  "What is the highest salary?", "Who earns the most?", "Who is the highest paid employee?",
                  "salary of EMP1001", "What is the IT manager's salary?"],
    "₹1,09,000": ["average salary"],
    "Priya Sharma manages the IT department": ["Who manages the IT department?", "who is the manager of IT",
                                               "who is the IT manager?", "who manages it",
                                               "Who is the head of information technology?",
                                               "Who is Rahul's manager?", "Which department does Priya manage?"],
    "Ananya Rao manages the Finance": ["Who manages Finance?", "finance department manager"],
    "Karan Mehta manages the HR": ["Who manages HR?", "Who leads the human resources department?"],
    "20 days of annual": ["How many annual leave days are available?", "annual leave entitlement",
                          "What is the leave policy?"],
    "10 days of paid sick": ["How many sick leave days are available?", "sick leaves"],
    "maximum of 5 unused": ["Can I carry forward annual leave?", "carry forward leave",
                            "Can I carry forward 8 days of leave?", "How many unused leave days can be carried forward?"],
    "managed by Karan Mehta": ["Who manages PRJ003?", "Who manages PRJ003 and what is its status?", "Who is the manager of the onboarding project?",
                               "Who manages the Employee Onboarding Program?"],
    "status Planned": ["What is the status of PRJ003?", "Is PRJ003 completed?", "which projects are planned"],
    "Customer Portal Revamp": ["Which projects are in progress?", "projects managed by Priya", "IT budget",
                               "Which project has the highest budget?"],
    "EMP1024": ["What is Rahul Nair's employee ID?"],
    "rahul@technova.com": ["What is Rahul's email?", "Who is Rahul?"],
    "Accountant": ["What is Meera's role?"],
    "are 2 employees": ["How many employees work in Finance?", "who works in finance"],
    "are 5 employees": ["How many employees are there?"],
    "There are 3 departments": ["How many departments are there?"],
    "no Legal department": ["Legal department expenses", "Who manages the legal department?"],
    "no record with ID EMP9999": ["salary of EMP9999"],
    "no matching expense records for 2024": ["IT expenses in 2024"],
    "do not say whether": ["What is Priya's monthly salary?"],
}

# Not fully understood, so these must go to normal RAG.
FALLBACK = ["What is the maternity leave policy?", "What is the Singapore office address?",
            "Why did IT expenses increase?", "IT expenses excluding hardware", "How much does it cost?",
            "travel expenses", "How many annual leave days does Rahul have left?", "salary of John",
            "Who manages IT and what is their salary?", "When was PRJ001 completed?",
            "Does IT spend more than HR?", "hello", ""]


class FactTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.path = self.folder / "extracted_documents.json"
        self.path.write_text(json.dumps(extracted()), encoding="utf-8")
        for name, value in (("EXTRACTED_PATH", self.path), ("DATA_DIR", self.folder)):
            p = patch.object(records, name, value)
            p.start()
            self.addCleanup(p.stop)

    def test_every_wording_gives_the_same_fact(self):
        for expected, questions in CASES.items():
            for question in questions:
                with self.subTest(question):
                    result = answer_fact(question)
                    self.assertIsNotNone(result)
                    self.assertIn(expected, result["answer"])

    def test_not_understood_falls_back(self):
        for question in FALLBACK:
            with self.subTest(question):
                self.assertIsNone(answer_fact(question))

    def test_citations_match_sources(self):
        result = answer_fact("IT expenses")
        self.assertEqual([s["record_id"] for s in result["sources"]], ["EXP001", "EXP002", "EXP003"])
        self.assertIn("[SOURCE 3]", result["answer"])

    def test_refreshed_data_wins_and_local_file_is_fallback(self):
        local = self.folder / "expenses.json"
        local.write_text(json.dumps([exp("EXP001", "IT", "Old", 7)]), encoding="utf-8")
        self.assertIn("₹20,50,000", answer_fact("IT expenses")["answer"])
        self.path.unlink()
        self.assertIn("₹7", answer_fact("IT expenses")["answer"])


if __name__ == "__main__":
    unittest.main()
