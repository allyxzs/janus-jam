"""Testes do servidor web do Janus Jam (endpoints + dashboard)."""

import json
import os
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

from janus.server import JanusRequestHandler


def _http(method: str, url: str, payload: dict | None = None):
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            return resp.status, resp.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8")


class TestServer(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls._tmp = tempfile.TemporaryDirectory()
        os.environ["JANUS_HISTORY_DIR"] = cls._tmp.name
        cls._server = ThreadingHTTPServer(("127.0.0.1", 0), JanusRequestHandler)
        cls.port = cls._server.server_address[1]
        cls._thread = threading.Thread(target=cls._server.serve_forever, daemon=True)
        cls._thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls._server.shutdown()
        cls._server.server_close()
        cls._tmp.cleanup()
        os.environ.pop("JANUS_HISTORY_DIR", None)

    def url(self, path: str) -> str:
        return f"http://127.0.0.1:{self.port}{path}"

    def test_health(self) -> None:
        status, body = _http("GET", self.url("/api/health"))
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["status"], "ok")
        self.assertEqual(json.loads(body)["version"], "2.0.0")

    def test_dashboard_served(self) -> None:
        status, body = _http("GET", self.url("/"))
        self.assertEqual(status, 200)
        self.assertIn("Janus Jam", body)
        self.assertIn("Nova análise", body)
        self.assertIn("Decida com clareza", body)

    def test_profiles_include_startup(self) -> None:
        status, body = _http("GET", self.url("/api/profiles"))
        self.assertEqual(status, 200)
        profiles = json.loads(body)["profiles"]
        self.assertIn("startup", profiles)
        self.assertEqual(len(profiles["startup"]), 5)
        self.assertAlmostEqual(
            sum(c["weight"] for c in profiles["startup"]), 1.0, places=6
        )

    def test_analyze_mock_end_to_end(self) -> None:
        status, body = _http(
            "POST",
            self.url("/api/analyze"),
            {
                "problem": "Migrar monólito sem downtime",
                "goal": "Deploy 60% mais rápido",
                "constraints": ["Equipe de 4 pessoas"],
                "profile": "balanced",
                "provider": "mock",
            },
        )
        self.assertEqual(status, 200)
        report = json.loads(body)
        self.assertEqual(report["recommended"]["approach"]["id"], "A2")
        self.assertTrue(bool(report["id"]))
        self.assertTrue(bool(report["created_at"]))
        self.assertTrue(bool(report["sensitivity_sweep"]))
        self.assertEqual(len(report["sensitivity_sweep"]), 10)  # 5 critérios × 2
        self.assertGreaterEqual(len(report["action_plan"]), 3)
        self._last_id = report["id"]

    def test_history_and_decision_roundtrip(self) -> None:
        _, body = _http(
            "POST",
            self.url("/api/analyze"),
            {"problem": "Escolher banco de dados", "provider": "mock"},
        )
        decision_id = json.loads(body)["id"]
        status, hist_body = _http("GET", self.url("/api/history?limit=5"))
        self.assertEqual(status, 200)
        ids = [d["id"] for d in json.loads(hist_body)["decisions"]]
        self.assertIn(decision_id, ids)

        status, one_body = _http("GET", self.url(f"/api/decision/{decision_id}"))
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(one_body)["problem"], "Escolher banco de dados")

        status, _ = _http("GET", self.url("/api/decision/inexistente"))
        self.assertEqual(status, 404)

    def test_analyze_requires_problem(self) -> None:
        status, body = _http("POST", self.url("/api/analyze"), {"problem": "   "})
        self.assertEqual(status, 400)
        self.assertIn("problem", json.loads(body)["error"])

    def test_analyze_unknown_profile_returns_400(self) -> None:
        status, body = _http(
            "POST",
            self.url("/api/analyze"),
            {"problem": "X", "profile": "inexistente", "provider": "mock"},
        )
        self.assertEqual(status, 400)

    def test_analyze_rejects_invalid_inputs(self) -> None:
        for payload in (
            {"problem": "X", "constraints": "not a list"},
            {"problem": "X", "num_approaches": "invalid"},
            {"problem": "X", "num_approaches": 7},
            {"problem": "X" * 5001},
            {"problem": "X", "constraints": ["Y" * 501]},
        ):
            with self.subTest(payload=payload):
                status, _ = _http("POST", self.url("/api/analyze"), payload)
                self.assertEqual(status, 400)

    def test_history_limit_is_bounded(self) -> None:
        status, body = _http("GET", self.url("/api/history?limit=-1"))
        self.assertEqual(status, 200)
        self.assertLessEqual(len(json.loads(body)["decisions"]), 1)

    def test_unknown_route_returns_404(self) -> None:
        status, _ = _http("GET", self.url("/api/nada-aqui"))
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main()
