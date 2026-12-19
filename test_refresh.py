"""Offline tests: python -m unittest test_refresh -v  (no network, no keys)."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import ingest_all
from answering import answer_generator as ag
from ingestion import document_loader as dl
from ingestion import drive_loader as drive
from processing import chunking
from retrieval import advanced_retriever as ar
from retrieval import vector_store as vs


def info(i, name):
    return {"id": i, "name": name, "mimeType": "application/json"}


A, B = info("A", "a.json"), info("B", "b.json")


class RefreshTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.dir = Path(folder.name)
        out = io.StringIO()
        for p in (patch.object(dl, "OUTPUT_FILE", self.dir / "extracted.json"),
                  patch.object(dl, "REPORT_FILE", self.dir / "report.json"),
                  patch.object(dl, "connect_drive"),
                  patch.object(drive, "DOWNLOAD_DIR", self.dir),
                  contextlib.redirect_stdout(out)):
            p.__enter__()
            self.addCleanup(p.__exit__, None, None, None)
        old = [dl.make_document('{"v": "old"}', f, record_id=f["id"]) for f in (A, B)]
        (self.dir / "extracted.json").write_text(json.dumps(old))

    def load(self, contents, failed=()):
        """Run the loader; contents maps a downloaded file's info to its text."""
        done = []
        for f, text in contents:
            path = self.dir / f"{f['id']}_{f['name']}"
            path.write_text(text)
            done.append({"file_info": f, "file_path": str(path)})
        failures = [{"file_info": f, "reason": "Download failed: timeout"} for f in failed]
        with patch.object(dl, "download_drive_files", return_value=(done, failures)):
            report = dl.main()
        docs = json.loads((self.dir / "extracted.json").read_text())
        return report, {d["metadata"]["file_id"]: d["text"] for d in docs}

    def test_failed_download_keeps_previous_data(self):
        report, docs = self.load([(A, '[{"v": "new"}]')], failed=[B])
        self.assertIn("new", docs["A"])
        self.assertIn("old", docs["B"])
        self.assertEqual({r["file_name"]: r["status"] for r in report},
                         {"a.json": "SUCCESS", "b.json": "FAILED"})

    def test_failed_extraction_keeps_previous_data(self):
        _, docs = self.load([(A, '[{"v": "new"}]'), (B, "not json")])
        self.assertIn("old", docs["B"])

    def test_replaced_file_that_fails_keeps_old_version(self):
        _, docs = self.load([(A, '[{"v": "new"}]')], failed=[info("B2", "b.json")])
        self.assertIn("old", docs["B"])

    def test_deleted_file_is_removed(self):
        _, docs = self.load([(A, '[{"v": "new"}]')])
        self.assertEqual(set(docs), {"A"})

    def test_empty_listing_changes_nothing(self):
        with patch.object(drive, "get_drive_files", return_value=[]):
            with self.assertRaises(RuntimeError):
                drive.download_drive_files(None, "folder")

    def test_broken_download_keeps_old_file(self):
        (self.dir / "A_a.json").write_text("good")
        with patch.object(drive, "get_drive_files", return_value=[A]), \
             patch.object(drive, "MediaIoBaseDownload", side_effect=OSError("network")):
            done, failed = drive.download_drive_files(SimpleNamespace(
                files=lambda: SimpleNamespace(get_media=lambda **k: None)), "folder")
        self.assertEqual((done, len(failed)), ([], 1))
        self.assertEqual((self.dir / "A_a.json").read_text(), "good")

    def refresh(self, report, stale_error=None):
        logs = []
        with patch.object(dl, "main", return_value=report), patch.object(chunking, "main"), \
             patch.object(vs, "main"), patch.object(ingest_all, "remove_stale", side_effect=stale_error):
            problems = ingest_all.run_ingestion(log=logs.append)
        return problems, "\n".join(logs)

    def test_message_matches_the_outcome(self):
        ok = {"file_name": "a.json", "status": "SUCCESS"}
        bad = {"file_name": "b.json", "status": "FAILED", "reason": "timeout", "kept_documents": 3}
        problems, logs = self.refresh([ok])
        self.assertEqual(problems, [])
        self.assertIn("Knowledge base is up to date", logs)
        for report, error, text in (([ok, bad], None, "b.json was not updated"),
                                    ([ok], OSError("x"), "Old vectors could not be removed")):
            problems, logs = self.refresh(report, error)
            self.assertIn(text, problems[0])
            self.assertIn("NOT fully up to date", logs)
            self.assertNotIn("Knowledge base is up to date", logs)


class AnswerPathTests(unittest.TestCase):
    def test_best_results_survive_the_threshold(self):
        docs = [{"text": str(i), "file_name": "f", "record_id": i} for i in range(6)]
        reranker = SimpleNamespace(predict=lambda pairs: [-9, -8, -7, -6, -5.5, -5])
        with contextlib.redirect_stdout(io.StringIO()), patch.object(ar, "MIN_RERANK_SCORE", -4.0):
            kept = ar.rerank_results("q", docs, reranker)
        self.assertEqual([d["record_id"] for d in kept], [5, 4, 3])

    def ask(self, *replies):
        replies = iter(replies)
        create = lambda **k: SimpleNamespace(choices=[SimpleNamespace(
            message=SimpleNamespace(content=next(replies)))])
        client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
        with contextlib.redirect_stdout(io.StringIO()):
            return ag.generate_answer(client, "q", [{"text": "x", "file_name": "f", "record_id": 1}])

    def test_empty_or_uncited_reply_is_retried(self):
        self.assertEqual(self.ask("", "no citation", "Yes [SOURCE 1]")["answer"], "Yes [SOURCE 1]")
        self.assertEqual(self.ask("a", "b", "c")["answer"], ag.NO_ANSWER)
        self.assertEqual(self.ask("", "", "")["answer"], ag.SERVICE_UNAVAILABLE)


if __name__ == "__main__":
    unittest.main()
