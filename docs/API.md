# API do Janus Jam (`janus serve`)

O servidor do Janus Jam (só biblioteca padrão, sem dependências) serve o dashboard em `/` e uma API JSON em `/api/*`. Por padrão ele escuta em `127.0.0.1:8765`.

```bash
janus serve                 # http://127.0.0.1:8765/
janus serve --port 8080     # outra porta
janus serve --host 0.0.0.0  # expor na rede local
janus serve --open          # abre o navegador ao subir
```

Variáveis de ambiente: `JANUS_PORT` (só documentada; a porta é definida pela flag `--port`) e `JANUS_HISTORY_DIR` (onde fica o `history.jsonl`, padrão `~/.janus`).

## Endpoints

### `GET /`

Serve o dashboard (`src/janus/dashboard/index.html`). Se o servidor não encontrar o arquivo, responde `500` com `{"error": "Dashboard não encontrado no pacote."}`.

### `GET /api/health`

```json
{ "status": "ok", "version": "2.0.0" }
```

### `GET /api/profiles`

Devolve os 5 perfis com critérios, pesos, descrições e notas mínimas de veto:

```json
{
  "profiles": {
    "balanced": [
      { "name": "impact", "label": "Impacto", "weight": 0.30,
        "description": "...", "min_acceptable": null },
      ...
    ],
    "startup": [ ... ]
  }
}
```

### `GET /api/history?limit=N`

Lista as decisões salvas, da mais recente para a mais antiga (`limit` padrão: 20; mínimo 1, máximo 100).

```json
{
  "decisions": [
    {
      "id": "20261208-a1b2c3d4",
      "problem": "Migrar monólito sem downtime",
      "created_at": "2026-12-08T07:46:00-03:00",
      "provider": "mock:deterministic",
      "confidence": "moderada (empate técnico — considere validação rápida)",
      "recommended": { "id": "A2", "name": "Arquitetura Híbrida Pragmática", "weighted_score": 8.19 }
    }
  ]
}
```

### `GET /api/decision/<id>`

Devolve o relatório completo da decisão. O `id` pode ser um prefixo (ex.: `20261208-a1b2`). Responde `404` com `{"error": "Decisão não encontrada: <id>"}` quando não existe.

### `POST /api/analyze`

Executa o pipeline completo e salva a decisão no histórico (salvo `save_history: false`).

**Requisição:**

```json
{
  "problem": "Escolher stack mobile",
  "goal": "Lançar em 90 dias",
  "constraints": ["Time de 5 pessoas"],
  "profile": "startup",
  "num_approaches": 3,
  "provider": "mock",
  "model": null,
  "save_history": true
}
```

- `problem` — obrigatório (string não vazia, até 5000 caracteres). `goal`: até 2000 caracteres. `constraints`: até 20 strings de até 500 caracteres. Corpo JSON: até 64 KiB.
- `profile` — um dos perfis (`balanced`, `conservative`, `aggressive`, `frugal`, `startup`); padrão `balanced`. Perfil desconhecido responde `400`.
- `provider` — `mock` (padrão), `openai` ou `ollama`. `openai` exige `OPENAI_API_KEY` no ambiente ou `.env`; `ollama` exige o Ollama rodando.
- `num_approaches` — inteiro de 2 a 6; padrão 3.

**Resposta (200):** o relatório completo em JSON — mesmo formato de `report.to_dict()`:

```json
{
  "id": "20261208-a1b2c3d4",
  "created_at": "2026-12-08T07:46:00-03:00",
  "problem": "Escolher stack mobile",
  "goal": "Lançar em 90 dias",
  "recommended": { "...": "..." },
  "runner_up": { "...": "..." },
  "all_evaluations": [ "..." ],
  "criteria": [ "..." ],
  "confidence": "moderada (empate técnico — considere validação rápida)",
  "sensitivity_note": "Robusta: 'A1' mantém a liderança ...",
  "sensitivity_sweep": [
    { "criterion": "impact", "label": "Impacto", "direction": "-20%",
      "leader_id": "A1", "leader_name": "...", "flips": true }
  ],
  "decision_rationale": "...",
  "action_plan": ["...", "..."],
  "fallback_trigger": "...",
  "provider": "mock:deterministic"
}
```

**Erros:**

| Status | Quando |
| --- | --- |
| `400` | `problem` vazio/ausente, perfil ou provedor desconhecido, corpo JSON inválido |
| `404` | Rota inexistente |
| `500` | Falha ao executar a análise (ex.: provedor fora do ar) — o corpo traz `{"error": "..."}` |

## Exemplos

```bash
# saúde
curl -s http://127.0.0.1:8765/api/health

# perfis
curl -s http://127.0.0.1:8765/api/profiles | python3 -m json.tool | head -30

# analisar (mock) e salvar
curl -s -X POST http://127.0.0.1:8765/api/analyze \
  -H 'Content-Type: application/json' \
  -d '{"problem": "Migrar monólito sem downtime", "profile": "conservative", "provider": "mock"}' \
  | python3 -c "import json,sys; d=json.load(sys.stdin); print(d['recommended']['approach']['name'], d['recommended']['weighted_score'])"

# histórico e decisão
curl -s "http://127.0.0.1:8765/api/history?limit=3"
curl -s http://127.0.0.1:8765/api/decision/20261208-a1b2
```
