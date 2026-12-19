"""Offline tests: run with  python -m unittest test_kb_tools -v  (no API keys)."""
import unittest
from unittest.mock import patch

from tools import kb_tools

DOCS = [{"text": "IT manager is Priya Sharma.", "file_name": "departments.xml",
         "record_id": "dept-1"}]


class KBToolTests(unittest.TestCase):
    def test_summary_keeps_valid_citations(self):
        with patch.object(kb_tools, "_search", return_value=DOCS), \
             patch.object(kb_tools, "_complete", return_value="**Overview** Priya manages IT. [1]"):
            out = kb_tools.summarize(topic="IT")
        self.assertIn("Sources:", out)
        self.assertIn("departments.xml", out)

    def test_uncited_answer_rejected(self):
        with patch.object(kb_tools, "_search", return_value=DOCS), \
             patch.object(kb_tools, "_complete", return_value="Priya manages IT."):
            self.assertEqual(kb_tools.summarize(topic="IT"), kb_tools.NO_EVIDENCE)

    def test_fake_citation_rejected(self):
        with patch.object(kb_tools, "_search", return_value=DOCS), \
             patch.object(kb_tools, "_complete", return_value="Fact. [7]"):
            self.assertEqual(kb_tools.summarize(topic="IT"), kb_tools.NO_EVIDENCE)

    def test_builtin_template_is_used(self):
        seen = {}
        def fake(system, user, max_tokens=0):
            seen["user"] = user
            return "# Department Brief\n- Manager: Priya Sharma [1]"
        with patch.object(kb_tools, "_search", return_value=DOCS), \
             patch.object(kb_tools, "_complete", side_effect=fake):
            out = kb_tools.build_document("department_brief", "IT")
        self.assertIn("Annual expenditure", seen["user"])
        self.assertIn("Sources:", out)

    def test_empty_inputs(self):
        self.assertIn("topic or a file_name", kb_tools.summarize())
        self.assertIn("template and a topic", kb_tools.build_document("", "x"))

    def test_local_file_lookup_and_missing(self):
        with patch.object(kb_tools, "_local_docs", return_value=[]):
            self.assertIn("No document matching", kb_tools.summarize(file_name="zzz"))

    def test_miscopied_amount_is_retried(self):
        docs = [{"text": '{\n  "name": "Priya",\n  "salary": 140000\n}',
                 "file_name": "employees.json", "record_id": "EMP1001"}]
        prompts = []
        replies = iter(["Priya earns ₹14,00,000 [1]", "Priya earns ₹1,40,000 [1]"])
        def fake(system, user, max_tokens=0):
            prompts.append(user)
            return next(replies)
        with patch.object(kb_tools, "_local_docs", return_value=docs), \
             patch.object(kb_tools, "_complete", side_effect=fake):
            out = kb_tools.summarize(file_name="employees.json")
        self.assertIn("₹1,40,000", prompts[0])
        self.assertIn("₹1,40,000 [1]", out)
        self.assertEqual(len(prompts), 2)

    def test_langchain_wrappers_registered(self):
        names = {t.name for t in kb_tools.KB_TOOLS}
        self.assertEqual(names, {"summarize_knowledge_base", "generate_document"})


if __name__ == "__main__":
    unittest.main()
