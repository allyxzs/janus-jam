"""Histórico local de decisões do Janus Jam (arquivo JSONL, sem dependências).

Cada análise salva uma linha JSON com o relatório completo em
``JANUS_HISTORY_DIR/history.jsonl`` (padrão: ``~/.janus/history.jsonl``).
O dashboard e os comandos ``janus history`` / ``janus show`` leem daqui.
"""

from __future__ import annotations

import json
import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

DEFAULT_DIR_NAME = ".janus"
HISTORY_FILENAME = "history.jsonl"


def history_dir(explicit: str | Path | None = None) -> Path:
    """Resolve o diretório do histórico (argumento > env > ~/.janus)."""
    if explicit:
        return Path(explicit).expanduser()
    env_dir = os.getenv("JANUS_HISTORY_DIR")
    if env_dir:
        return Path(env_dir).expanduser()
    return Path.home() / DEFAULT_DIR_NAME


def history_path(explicit: str | Path | None = None) -> Path:
    """Caminho do arquivo JSONL do histórico."""
    return history_dir(explicit) / HISTORY_FILENAME


def new_decision_id() -> str:
    """Gera um id curto e legível: data + 8 hex (ex.: 20261208-a1b2c3d4)."""
    return f"{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:8]}"


def now_iso() -> str:
    """Data/hora atual em ISO 8601 com fuso local."""
    return datetime.now().astimezone().isoformat(timespec="seconds")


def save_report(report_dict: dict[str, Any], explicit: str | Path | None = None) -> str:
    """Anexa um relatório ao histórico e devolve o id usado.

    Se o dicionário não tiver ``id`` ou ``created_at``, eles são preenchidos.
    """
    path = history_path(explicit)
    path.parent.mkdir(parents=True, exist_ok=True)
    data = dict(report_dict)
    if not data.get("id"):
        data["id"] = new_decision_id()
    if not data.get("created_at"):
        data["created_at"] = now_iso()
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(data, ensure_ascii=False) + "\n")
    return str(data["id"])


def list_reports(
    limit: int = 20, explicit: str | Path | None = None
) -> list[dict[str, Any]]:
    """Lista as decisões salvas, da mais recente para a mais antiga."""
    path = history_path(explicit)
    if not path.is_file():
        return []
    rows: list[dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    rows.reverse()
    return rows[: max(0, limit)] if limit else rows


def load_report(
    decision_id: str, explicit: str | Path | None = None
) -> dict[str, Any] | None:
    """Busca uma decisão pelo id (prefixo também vale, ex.: 20261208-a1b2)."""
    for row in list_reports(limit=0, explicit=explicit):
        row_id = str(row.get("id", ""))
        if row_id == decision_id or row_id.startswith(decision_id):
            return row
    return None
