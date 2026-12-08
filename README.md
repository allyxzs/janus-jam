# Janus Jam

[![CI](https://github.com/allyxzs/janus-jam/actions/workflows/ci.yml/badge.svg)](https://github.com/allyxzs/janus-jam/actions/workflows/ci.yml)
[![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/license-MIT-green.svg)](LICENSE)
[![Version 1.0.0](https://img.shields.io/badge/version-1.0.0-8b5cf6.svg)](CHANGELOG.md)

![Demonstração do dashboard Janus Jam](assets/demo.gif)

> **Janus Jam** é o super update do [Janus Agent](https://github.com/allyxzs/janus-agent) (v0.2.0): o mesmo agente de decisão estratégica — explorar possibilidades, avaliar trade-offs com matriz multicritério, testar a sensibilidade e definir a melhor abordagem — agora com **dashboard web**, **histórico de decisões**, **teste de sensibilidade completo** e um **novo perfil Startup**. Tudo em Python 3.10+ com **zero dependências no core**.

Inspirado no deus romano das transições e escolhas — que olha simultaneamente para o passado (contexto e restrições) e para o futuro (riscos e desdobramentos) — o Janus evita respostas impulsivas dividindo o raciocínio em etapas auditáveis. O Jam é a jam session dessa ideia: decidir em fluxo, ver tudo na tela e guardar cada decisão.

---

## O que mudou do Janus Agent v0.2.0 para o Janus Jam v1.0.0

| Área | Janus Agent v0.2.0 | Janus Jam v1.0.0 |
| --- | --- | --- |
| Interface | Só CLI | **Dashboard web** (arquivo único, zero deps) + CLI |
| Servidor | — | **`janus serve`** — dashboard + API JSON (só stdlib) |
| Histórico | Cada análise se perdia | **Histórico local** (JSONL em `~/.janus/`) + `janus history` / `janus show` |
| Sensibilidade | 1 teste (critério dominante −20%) | **Varredura completa**: cada critério ±20%, com tabela de trocas de liderança |
| Perfis | 4 (`balanced`, `conservative`, `aggressive`, `frugal`) | **5 — novo `startup`** (velocidade + impacto, caixa enxuto) |
| Mock | Justificativa fixa elogiando sempre A2 | **Mock coerente com o vencedor** (A1, A2 ou A3) |
| Relatórios | Texto, JSON e Markdown | + **id e data** em cada relatório, exportação pelo dashboard |
| Testes | 10 testes | **35 testes** (histórico, sweep, servidor, CLI) |

---

## Dashboard — "Decida com clareza."

O dashboard é um único arquivo HTML (`src/janus/dashboard/index.html`), sem dependências externas, com a linguagem visual de um painel de gestão moderno: tema escuro, cards em vidro, sidebar e acentos em gradiente azul → violeta → rosa.

![Painel inicial do Janus Jam](assets/print-inicio.png)

**O que dá pra fazer nele:**

- **Nova análise** — problema, objetivo, restrições (chips), perfil, quantidade de abordagens e provedor.
- **Modo demonstração (offline)** — o motor inteiro roda no navegador: mesmos dados do `MockProvider` e o mesmo motor determinístico do Python. Funciona abrindo o arquivo, sem internet e sem servidor.
- **Modo servidor** — quando o dashboard é servido por `janus serve`, ele usa o agente Python de verdade (mock, OpenAI ou Ollama) e lê o histórico do servidor.
- **Resultado completo** — cartão da abordagem vencedora com nota, ranking com barras por critério, vetos, prós/contras, pré-mortem, justificativa, plano de ação com checklist clicável (salvo no navegador) e gatilho de contingência.
- **Nota de hoje, Minhas decisões e Atividade** — a justificativa da última decisão, o histórico clicável e o gráfico das notas vencedoras.
- **Exportar** — baixar o relatório em Markdown ou JSON, ou copiar o Markdown.

![Resultado de uma análise no dashboard](assets/print-resultado.png)

### Perfis de decisão

![Perfis de decisão do Janus Jam](assets/print-perfis.png)

| Perfil | Foco | Quando usar |
| --- | --- | --- |
| `balanced` | Impacto 30% · Viabilidade 25% · Risco 20% | O padrão sensato para a maioria das decisões |
| `conservative` | Risco 35% (veto < 6.5) · Viabilidade 25% | Sistemas críticos, dinheiro e reputação em jogo |
| `aggressive` | Impacto 45% · Velocidade 25% | Janela de oportunidade curta, dá pra arriscar |
| `frugal` | Custo 35% (veto < 6.0) · Viabilidade 25% | Orçamento apertado, cada real conta |
| `startup` *(novo)* | Velocidade 35% · Impacto 30% | Validar rápido, gastar pouco, crescer |

---

## Arquitetura de Decisão

```text
Problema + Restrições + Perfil
             │
             ▼
┌────────────────────────────────────┐
│ 1. EXPLORER (Divergência)          │  Gera abordagens distintas (Conservadora, Equilibrada, Arrojada)
└────────────────┬───────────────────┘
                 ▼
┌────────────────────────────────────┐
│ 2. EVALUATOR (Análise)             │  Pontua critérios (0-10) + Pre-Mortem (modos de falha)
└────────────────┬───────────────────┘
                 ▼
┌────────────────────────────────────┐
│ 3. SCORING ENGINE (Determinístico) │  Ponderação + vetos + confiança + VARREDURA de sensibilidade (±20%)
└────────────────┬───────────────────┘
                 ▼
┌────────────────────────────────────┐
│ 4. ARBITER (Síntese)               │  Justificativa + Plano de Ação + Gatilho de Contingência
└────────────────┬───────────────────┘
                 ▼
┌────────────────────────────────────┐
│ 5. HISTÓRICO (Novo)                │  Relatório com id/data salvo em JSONL — consultável no CLI e no dashboard
└────────────────────────────────────┘
```

---

## Instalação

```bash
git clone https://github.com/allyxzs/janus-jam.git
cd janus-jam
pip install -e .
```

Configure suas credenciais (opcional se usar `ollama` ou `mock`):

```bash
cp .env.example .env
```

---

## Uso rápido

### Dashboard web

```bash
janus serve
# Janus Jam v1.0.0 no ar: http://127.0.0.1:8765/
```

Abra o endereço no navegador. Para abrir direto:

```bash
janus serve --open
```

Sem servidor, o dashboard também funciona abrindo o arquivo direto:

```bash
# abra src/janus/dashboard/index.html no navegador (modo demonstração)
```

### Via CLI

Listar os perfis de decisão disponíveis:

```bash
janus profiles
```

Rodar análise offline (`mock`) e exportar em Markdown para um arquivo:

```bash
janus analyze "Migrar monólito para microsserviços sem downtime" \
  --goal "Reduzir tempo de deploy em 60%" \
  --constraint "Equipe de 4 pessoas" \
  --profile conservative \
  --provider mock \
  --markdown \
  --output decisao.md
```

Consultar o histórico e reabrir uma decisão:

```bash
janus history
janus history --limit 5 --json
janus show 20261208-a1b2c3d4
janus show 20261208 --markdown
```

Para não registrar uma análise no histórico:

```bash
janus analyze "Teste rápido" --provider mock --no-save
```

Usando **OpenAI** (com `OPENAI_API_KEY` no `.env` ou ambiente):

```bash
janus analyze "Definir arquitetura de cache para API de alta carga" \
  --provider openai \
  --model gpt-4o-mini
```

Usando **Ollama** localmente:

```bash
janus analyze "Escolher stack para aplicativo mobile multiplataforma" \
  --provider ollama \
  --model llama3.1
```

### API HTTP

O `janus serve` expõe uma API JSON — veja a referência completa em [docs/API.md](docs/API.md):

| Método | Rota | O que faz |
| --- | --- | --- |
| `GET` | `/` | Dashboard |
| `GET` | `/api/health` | Status e versão |
| `GET` | `/api/profiles` | Perfis com pesos e vetos |
| `GET` | `/api/history?limit=N` | Decisões salvas |
| `GET` | `/api/decision/<id>` | Relatório completo |
| `POST` | `/api/analyze` | Executa o pipeline e salva no histórico |

```bash
curl -s -X POST http://127.0.0.1:8765/api/analyze \
  -H 'Content-Type: application/json' \
  -d '{"problem": "Escolher stack mobile", "profile": "startup", "provider": "mock"}'
```

### Via Python SDK

```python
from janus import JanusAgent, OpenAICompatibleProvider

agent = JanusAgent(provider=OpenAICompatibleProvider(model="gpt-4o-mini"))

report = agent.analyze(
    problem="Nosso banco de dados principal está atingindo 90% de CPU nos horários de pico.",
    goal="Estabilizar latência p95 abaixo de 150ms em 60 dias.",
    constraints=["Sem janela de manutenção longa", "Orçamento limitado"],
    profile="balanced",
)

print("Melhor abordagem:", report.recommended.approach.name)
print("Nota:", report.recommended.weighted_score)
print("Confiança:", report.confidence)
print("Sensibilidade:", report.sensitivity_note)
print("Id da decisão:", report.id)  # salva em ~/.janus/history.jsonl
```

---

## Teste de sensibilidade completo

O v0.2.0 testava só o critério dominante com −20% de peso. O Jam varre **todos os critérios, nos dois sentidos** (±20%) e registra, para cada combinação, quem lidera e se houve troca:

```text
Critério            Variação   Líder   Efeito
Impacto             -20%       [A1]    ⚠ troca o líder
Impacto             +20%       [A2]    mantém
Viabilidade         -20%       [A2]    mantém
...
```

No relatório (`sensitivity_sweep`) e no dashboard, a tabela mostra exatamente onde a decisão é frágil — se mexer um pouco num peso muda o vencedor, vale validar aquele critério antes de decidir.

---

## Estrutura do Projeto

```text
janus-jam/
├── .github/
│   ├── ISSUE_TEMPLATE/
│   └── workflows/ci.yml
├── assets/
│   ├── demo.gif
│   ├── print-inicio.png
│   ├── print-perfis.png
│   └── print-resultado.png
├── docs/
│   └── API.md
├── examples/
│   ├── basic_usage.py
│   └── custom_criteria.py
├── src/janus/
│   ├── __init__.py       # v1.0.0 — exports do Jam
│   ├── agent.py          # Orquestração Explorar -> Avaliar -> Decidir (+ histórico)
│   ├── cli.py            # CLI: analyze, profiles, serve, history, show
│   ├── dashboard/
│   │   └── index.html    # Dashboard web (arquivo único, zero deps)
│   ├── env.py            # Carregador leve de .env sem dependências
│   ├── formatters.py     # Saída em texto formatado e Markdown
│   ├── history.py        # Histórico local em JSONL (novo)
│   ├── models.py         # Dataclasses, critérios, perfis (+ startup) e DecisionReport.from_dict
│   ├── prompts.py        # Prompts estruturados das 3 fases
│   ├── providers.py      # OpenAI-compatível, Ollama e Mock (mock coerente com o vencedor)
│   ├── scoring.py        # Matriz ponderada, vetos, confiança e varredura de sensibilidade
│   └── server.py         # Servidor HTTP do dashboard + API (novo, só stdlib)
├── tests/
│   ├── test_agent.py
│   ├── test_history.py   # novo
│   ├── test_scoring.py
│   └── test_server.py    # novo
├── .env.example
├── .gitignore
├── CHANGELOG.md
├── CONTRIBUTING.md
├── LICENSE
├── pyproject.toml
├── README.md
└── requirements.txt
```

---

## Executando os Testes

```bash
pip install -e ".[dev]"
ruff check src tests examples
pytest -v
```

35 testes cobrindo o pipeline completo, o motor de pontuação e a varredura de sensibilidade, o histórico JSONL, o servidor HTTP (endpoints e dashboard) e a CLI.

## Licença

Distribuído sob a licença MIT. Consulte o arquivo [LICENSE](LICENSE) para mais detalhes.

---

*Janus Jam v1.0.0 — baseado no [Janus Agent v0.2.0](https://github.com/allyxzs/janus-agent) de @allyxzs.*
