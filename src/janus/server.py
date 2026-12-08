"""Servidor web do Janus Jam (apenas biblioteca padrão).

Serve o dashboard (``src/janus/dashboard/index.html``) e uma API JSON que
executa o agente Python de verdade:

- ``GET  /``                    → dashboard
- ``GET  /api/health``          → status e versão
- ``GET  /api/profiles``        → perfis de decisão com pesos e vetos
- ``GET  /api/history``         → decisões salvas (``?limit=N``)
- ``GET  /api/decision/<id>``   → relatório completo de uma decisão
- ``POST /api/analyze``         → executa o pipeline e salva no histórico
"""

from __future__ import annotations

import json
import os
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse

from janus import __version__
from janus.agent import JanusAgent
from janus.history import history_dir, list_reports, load_report
from janus.models import PROFILES
from janus.providers import MockProvider, OllamaProvider, OpenAICompatibleProvider

DASHBOARD_DIR = Path(__file__).resolve().parent / "dashboard"
MAX_BODY_BYTES = 64 * 1024


def _dashboard_file() -> Path:
    """Localiza o index.html do dashboard (pacote instalado ou repo)."""
    candidates = [
        DASHBOARD_DIR / "index.html",
        Path.cwd() / "dashboard" / "index.html",
        Path(__file__).resolve().parent.parent.parent / "dashboard" / "index.html",
    ]
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return candidates[0]


def _build_provider(name: str, model: str | None):
    provider_name = (name or "mock").lower().strip()
    if provider_name == "mock":
        return MockProvider()
    if provider_name == "ollama":
        return OllamaProvider(model=model)
    if provider_name == "openai":
        return OpenAICompatibleProvider(model=model)
    raise ValueError(f"Provedor desconhecido: '{name}'. Use openai, ollama ou mock.")


class JanusRequestHandler(BaseHTTPRequestHandler):
    """Handler HTTP: arquivos do dashboard + API JSON do agente."""

    protocol_version = "HTTP/1.1"
    server_version = f"JanusJam/{__version__}"

    # -- utilidades -----------------------------------------------------
    def log_message(self, *args: object) -> None:  # silencia o log padrão
        pass

    def _send_json(self, status: int, payload: object) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_text(self, status: int, body: bytes, content_type: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _read_json(self) -> dict:
        try:
            length = int(self.headers.get("Content-Length") or 0)
        except ValueError as exc:
            raise ValueError("Content-Length inválido.") from exc
        if length > MAX_BODY_BYTES:
            raise ValueError("Requisição excede o limite de 64 KiB.")
        if length <= 0:
            return {}
        raw = self.rfile.read(length)
        try:
            parsed = json.loads(raw.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise ValueError(f"Corpo JSON inválido: {exc}") from exc
        if not isinstance(parsed, dict):
            raise ValueError("O corpo da requisição precisa ser um objeto JSON.")
        return parsed

    # -- rotas ----------------------------------------------------------
    def do_GET(self) -> None:  # noqa: N802 - nome exigido pelo http.server
        parsed = urlparse(self.path)
        path = parsed.path.rstrip("/") or "/"

        if path == "/":
            index = _dashboard_file()
            if not index.is_file():
                self._send_json(500, {"error": "Dashboard não encontrado no pacote."})
                return
            self._send_text(200, index.read_bytes(), "text/html; charset=utf-8")
            return

        if path == "/api/health":
            self._send_json(200, {"status": "ok", "version": __version__})
            return

        if path == "/api/profiles":
            self._send_json(
                200,
                {
                    "profiles": {
                        name: [
                            {
                                "name": c.name,
                                "label": c.label,
                                "weight": c.weight,
                                "description": c.description,
                                "min_acceptable": c.min_acceptable,
                            }
                            for c in criteria
                        ]
                        for name, criteria in PROFILES.items()
                    }
                },
            )
            return

        if path == "/api/history":
            query = parse_qs(parsed.query)
            try:
                limit = max(1, min(int(query.get("limit", ["20"])[0]), 100))
            except ValueError:
                limit = 20
            rows = list_reports(limit=limit)
            summaries = [
                {
                    "id": r.get("id"),
                    "problem": r.get("problem"),
                    "created_at": r.get("created_at"),
                    "provider": r.get("provider"),
                    "confidence": r.get("confidence"),
                    "recommended": {
                        "id": (r.get("recommended") or {}).get("approach", {}).get("id"),
                        "name": (r.get("recommended") or {}).get("approach", {}).get("name"),
                        "weighted_score": (r.get("recommended") or {}).get("weighted_score"),
                    },
                }
                for r in rows
            ]
            self._send_json(200, {"decisions": summaries})
            return

        if path.startswith("/api/decision/"):
            decision_id = path.split("/api/decision/", 1)[1]
            report = load_report(decision_id)
            if report is None:
                self._send_json(404, {"error": f"Decisão não encontrada: {decision_id}"})
                return
            self._send_json(200, report)
            return

        self._send_json(404, {"error": f"Rota não encontrada: {path}"})

    def do_POST(self) -> None:  # noqa: N802 - nome exigido pelo http.server
        parsed = urlparse(self.path)
        if parsed.path.rstrip("/") != "/api/analyze":
            self._send_json(404, {"error": f"Rota não encontrada: {parsed.path}"})
            return
        try:
            payload = self._read_json()
            problem = str(payload.get("problem") or "").strip()
            if not problem:
                self._send_json(400, {"error": "O campo 'problem' é obrigatório."})
                return
            if len(problem) > 5000:
                raise ValueError("O problema deve ter até 5000 caracteres.")
            goal = str(payload.get("goal") or "").strip()
            if len(goal) > 2000:
                raise ValueError("O objetivo deve ter até 2000 caracteres.")
            constraints = payload.get("constraints") or []
            if (not isinstance(constraints, list) or len(constraints) > 20
                    or any(not isinstance(c, str) or len(c) > 500 for c in constraints)):
                raise ValueError("Use até 20 restrições de até 500 caracteres cada.")
            try:
                num_approaches = int(payload.get("num_approaches") or 3)
            except (TypeError, ValueError) as exc:
                raise ValueError("num_approaches deve ser um número entre 2 e 6.") from exc
            if not 2 <= num_approaches <= 6:
                raise ValueError("num_approaches deve estar entre 2 e 6.")
            if payload.get("profile") and payload["profile"] not in PROFILES:
                raise ValueError("Perfil de decisão desconhecido.")
            provider = _build_provider(
                str(payload.get("provider") or os.getenv("JANUS_PROVIDER", "mock")),
                payload.get("model"),
            )
            agent = JanusAgent(provider=provider)
            report = agent.analyze(
                problem,
                goal=goal,
                constraints=constraints,
                profile=payload.get("profile") or "balanced",
                num_approaches=num_approaches,
                save_history=bool(payload.get("save_history", True)),
            )
            self._send_json(200, report.to_dict())
        except ValueError as exc:
            self._send_json(400, {"error": str(exc)})
        except Exception as exc:  # noqa: BLE001 - erro vira 500 JSON
            self._send_json(500, {"error": f"Falha ao analisar: {exc}"})


def serve(
    host: str = "127.0.0.1",
    port: int = 8765,
    *,
    open_browser: bool = False,
) -> None:
    """Sobe o servidor do Janus Jam (bloqueia até Ctrl+C)."""
    server = ThreadingHTTPServer((host, port), JanusRequestHandler)
    url = f"http://{host}:{port}/"
    print(f"Janus Jam v{__version__} no ar: {url}")
    print(f"Dashboard: {url}  ·  Histórico em: {history_dir()}")
    print("Pressione Ctrl+C para encerrar.")
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nEncerrando Janus Jam. Até já!")
    finally:
        server.server_close()
