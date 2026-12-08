"""Testes do histórico local de decisões (JSONL)."""

import json
import tempfile
import unittest
from pathlib import Path

from janus.history import (
    history_path,
    list_reports,
    load_report,
    new_decision_id,
    save_report,
)


def _sample(i: int = 1) -> dict:
    return {
        "id": f"20261208-test{i:04d}",
        "problem": f"Problema de teste {i}",
        "created_at": "2026-12-08T07:00:00-03:00",
        "provider": "mock:deterministic",
        "confidence": "alta",
        "recommended": {
            "approach": {"id": "A2", "name": "Híbrida"},
            "weighted_score": 8.19,
        },
    }


class TestHistory(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self._tmp.name)

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def test_save_and_list_roundtrip(self) -> None:
        save_report(_sample(1), explicit=self.dir)
        save_report(_sample(2), explicit=self.dir)
        rows = list_reports(explicit=self.dir)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["id"], "20261208-test0002")  # mais recente primeiro
        self.assertEqual(rows[1]["problem"], "Problema de teste 1")

    def test_save_assigns_id_and_created_at_when_missing(self) -> None:
        row = {"problem": "Sem id", "recommended": {}}
        saved_id = save_report(row, explicit=self.dir)
        self.assertTrue(saved_id.startswith("20261208-") or len(saved_id) == 13)
        loaded = load_report(saved_id, explicit=self.dir)
        assert loaded is not None
        self.assertTrue(bool(loaded.get("created_at")))

    def test_load_by_prefix(self) -> None:
        save_report(_sample(1), explicit=self.dir)
        loaded = load_report("20261208-test", explicit=self.dir)
        self.assertIsNotNone(loaded)
        assert loaded is not None
        self.assertEqual(loaded["problem"], "Problema de teste 1")

    def test_load_missing_returns_none(self) -> None:
        self.assertIsNone(load_report("inexistente", explicit=self.dir))

    def test_empty_history_returns_empty_list(self) -> None:
        self.assertEqual(list_reports(explicit=self.dir), [])

    def test_limit_is_respected(self) -> None:
        for i in range(5):
            save_report(_sample(i + 1), explicit=self.dir)
        self.assertEqual(len(list_reports(limit=2, explicit=self.dir)), 2)

    def test_corrupted_lines_are_skipped(self) -> None:
        path = history_path(self.dir)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            '{"id": "ok-1", "problem": "bom"}\n'
            "isto não é json\n"
            '{"id": "ok-2", "problem": "bom 2"}\n',
            encoding="utf-8",
        )
        rows = list_reports(explicit=self.dir)
        self.assertEqual([r["id"] for r in rows], ["ok-2", "ok-1"])

    def test_new_decision_id_format(self) -> None:
        new_id = new_decision_id()
        date, suffix = new_id.split("-")
        self.assertEqual(len(date), 8)
        self.assertEqual(len(suffix), 8)
        self.assertTrue(json.dumps({"id": new_id}))


if __name__ == "__main__":
    unittest.main()
