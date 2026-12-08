# Changelog

Todas as alterações relevantes do **Janus Jam** serão documentadas neste arquivo.

## [2.0.0] - 2026-12-08 — Decision Studio

### Adicionado
- Novo visual responsivo inspirado na referência atmosférica, com curva SVG das notas reais do histórico, resumo, comparação em cartões e busca de decisões.
- Seleção de provedor e modelo no dashboard ao usar o servidor: mock, Ollama ou OpenAI compatível.
- Aviso explícito no modo demonstração e nos relatórios mock de que as avaliações são fixas e não específicas ao texto digitado.
- Validação de limites dos campos e tamanho do JSON na API; limite de histórico entre 1 e 100.
- Testes de entradas inválidas e limite de histórico.

## [1.0.0] - 2026-12-08 — Janus Jam (super update)

Baseado no Janus Agent v0.2.0, publicado como novo repositório `allyxzs/janus-jam`.

### Adicionado
- **Dashboard web** (`src/janus/dashboard/index.html`): arquivo único, zero dependências, com a linguagem visual de painel de gestão (tema escuro, sidebar, cards em vidro, gradiente azul → violeta → rosa). Nova análise, resultado completo (vencedor, ranking com barras por critério, vetos, prós/contras, pré-mortem, justificativa, plano de ação com checklist, gatilho de contingência), Nota de hoje, Minhas decisões, Atividade e Perfis.
- **Modo demonstração offline**: o motor inteiro roda no navegador — mesmos dados do `MockProvider` e o mesmo motor determinístico do Python (paridade verificada: A2 8.19 no balanced, A1 8.43 no conservative, A1 8.11 no startup).
- **`janus serve`**: servidor HTTP (só biblioteca padrão) que serve o dashboard e uma API JSON (`/api/health`, `/api/profiles`, `/api/history`, `/api/decision/<id>`, `/api/analyze`). Ver [docs/API.md](docs/API.md).
- **Histórico local de decisões** (`janus/history.py`): cada análise salva um relatório com `id` e `created_at` em JSONL (`~/.janus/history.jsonl`, ou `JANUS_HISTORY_DIR`); comandos `janus history` e `janus show <id>` (prefixo vale), `DecisionReport.from_dict` para reconstruir relatórios salvos.
- **Teste de sensibilidade completo** (`sensitivity_sweep`): varre cada critério com −20% e +20% de peso e registra quem lidera e se houve troca — 10 linhas por análise (5 critérios × 2). O `sensitivity_note` continua resumindo o critério dominante.
- **Novo perfil `startup`**: velocidade 35%, impacto 30%, custo 15% (veto < 4.0), viabilidade 10% (veto < 4.0), risco 10% (veto < 3.0).
- **Mock coerente com o vencedor**: a fase de síntese do `MockProvider` lê o vencedor do prompt e devolve justificativa e gatilho adequados a A1, A2 ou A3 (antes elogiava sempre A2).
- Flag `--no-save` no `janus analyze` para não registrar a análise no histórico.
- **35 testes** (eram 10): novos `test_history.py` (JSONL, prefixo, linhas corrompidas) e `test_server.py` (endpoints, dashboard, análise fim a fim); testes de sweep e do perfil startup em `test_scoring.py`; testes de id/sweep/histórico/CLI em `test_agent.py`.
- `docs/API.md` com a referência completa da API HTTP.

### Alterado
- Nome do projeto: `janus-agent` → `janus-jam`; versão `0.2.0` → `1.0.0`; URLs apontam para `allyxzs/janus-jam`.
- `DecisionReport` ganhou `id`, `created_at` e `sensitivity_sweep`.
- README reescrito com o dashboard (GIF + prints reais), tabela de mudanças, arquitetura atualizada e guia da API.

## [0.2.0] - 2026-11-21 (Janus Agent)

### Adicionado
- Perfis de decisão pré-configurados: `balanced`, `conservative`, `aggressive` e `frugal`.
- Novo subcomando `janus profiles` para inspecionar pesos e regras de veto no terminal.
- Exportação em Markdown (`--markdown`) com tabela comparativa e checklist de ações.
- Opção `--output` na CLI para salvar relatórios diretamente em disco.
- Análise automática de sensibilidade (`sensitivity_check`) no motor de pontuação.
- Carregamento automático de arquivo `.env` sem dependências externas (`janus.env.load_dotenv`).
- Retry com backoff exponencial em falhas transitórias de rede/HTTP nos provedores LLM.

### Corrigido
- Conformidade com PEP 639 no `pyproject.toml` (`setuptools>=77.0`, `license = "MIT"`), corrigindo falhas de build no GitHub Actions.
- Adicionado `fail-fast: false` e Python 3.13 na matriz do workflow de CI.
- Padronização de todas as linhas e ordenação de imports para passar integralmente no `ruff check` (`E`, `F`, `I`, `W`).
- Conversão resiliente de pontuações retornadas como string pelo LLM (`_safe_float`).

## [0.1.0] - 2026-11-20 (Janus Agent)

### Adicionado
- Release inicial com pipeline `Explorar -> Avaliar -> Decidir`, motor determinístico de pontuação/veto, CLI e provedores `OpenAICompatibleProvider`, `OllamaProvider` e `MockProvider`.
