"""Motor determinístico de pontuação multicritério, veto e sensibilidade."""

from __future__ import annotations

from janus.models import Criterion, EvaluationResult


def normalize_weights(criteria: list[Criterion]) -> dict[str, float]:
    """Normaliza os pesos dos critérios para que a soma seja igual a 1.0."""
    if not criteria:
        raise ValueError("É necessário fornecer ao menos um critério de avaliação.")

    total = sum(max(c.weight, 0.0) for c in criteria)
    if total <= 0:
        equal = 1.0 / len(criteria)
        return {c.name: equal for c in criteria}

    return {c.name: max(c.weight, 0.0) / total for c in criteria}


def clamp_score(value: float, low: float = 0.0, high: float = 10.0) -> float:
    """Garante que uma pontuação esteja dentro do intervalo [0, 10]."""
    return max(low, min(high, float(value)))


def score_evaluation(
    evaluation: EvaluationResult,
    criteria: list[Criterion],
) -> EvaluationResult:
    """Calcula a pontuação ponderada e verifica regras de veto."""
    weights = normalize_weights(criteria)
    weighted_sum = 0.0
    veto_reasons: list[str] = []

    for criterion in criteria:
        raw = evaluation.scores.get(criterion.name, 5.0)
        clamped = clamp_score(raw)
        evaluation.scores[criterion.name] = clamped
        weighted_sum += clamped * weights[criterion.name]

        if criterion.min_acceptable is not None and clamped < criterion.min_acceptable:
            veto_reasons.append(
                f"{criterion.label} abaixo do mínimo aceitável "
                f"({clamped:.1f} < {criterion.min_acceptable:.1f})"
            )

    evaluation.weighted_score = round(weighted_sum, 2)
    evaluation.vetoed = len(veto_reasons) > 0
    evaluation.veto_reasons = veto_reasons
    return evaluation


def rank_evaluations(
    evaluations: list[EvaluationResult],
    criteria: list[Criterion],
) -> list[EvaluationResult]:
    """Pontua e ordena abordagens priorizando opções sem veto e maior nota ponderada."""
    scored = [score_evaluation(ev, criteria) for ev in evaluations]
    return sorted(
        scored,
        key=lambda ev: (not ev.vetoed, ev.weighted_score),
        reverse=True,
    )


def compute_confidence(ranked: list[EvaluationResult]) -> str:
    """Define o nível de confiança com base na margem entre o 1º e o 2º colocado."""
    if not ranked:
        return "baixa"
    if ranked[0].vetoed:
        return "baixa (todas as opções sofreram veto — revisar restrições)"
    if len(ranked) == 1:
        return "alta"

    winner = ranked[0]
    runner_up = ranked[1]

    if runner_up.vetoed:
        return "alta"

    margin = winner.weighted_score - runner_up.weighted_score
    if margin >= 1.2:
        return "alta"
    if margin >= 0.5:
        return "média"
    return "moderada (empate técnico — considere validação rápida)"


def sensitivity_sweep(
    ranked: list[EvaluationResult],
    criteria: list[Criterion],
) -> list[dict[str, object]]:
    """Varre cada critério com -20% e +20% de peso e registra se a liderança muda.

    Devolve uma linha por (critério, direção) com o líder resultante e se houve
    troca em relação ao líder atual. É o teste de sensibilidade completo que
    alimenta a tabela do dashboard e o `sensitivity_note` do relatório.
    """
    sweep: list[dict[str, object]] = []
    non_vetoed = [ev for ev in ranked if not ev.vetoed]
    if len(non_vetoed) < 2 or not criteria:
        return sweep

    current_leader = non_vetoed[0]

    def _leader_with(adjusted: list[Criterion]) -> EvaluationResult:
        weights = normalize_weights(adjusted)
        scored = sorted(
            non_vetoed,
            key=lambda ev: sum(
                ev.scores.get(c.name, 5.0) * weights[c.name] for c in adjusted
            ),
            reverse=True,
        )
        return scored[0]

    for criterion in criteria:
        for direction, factor in (("-20%", 0.8), ("+20%", 1.2)):
            adjusted = [
                Criterion(
                    name=c.name,
                    label=c.label,
                    weight=c.weight * factor if c.name == criterion.name else c.weight,
                    description=c.description,
                    min_acceptable=c.min_acceptable,
                )
                for c in criteria
            ]
            leader = _leader_with(adjusted)
            sweep.append(
                {
                    "criterion": criterion.name,
                    "label": criterion.label,
                    "direction": direction,
                    "leader_id": leader.approach.id,
                    "leader_name": leader.approach.name,
                    "flips": leader.approach.id != current_leader.approach.id,
                }
            )
    return sweep


def sensitivity_check(
    ranked: list[EvaluationResult],
    criteria: list[Criterion],
) -> str:
    """Verifica se a liderança muda ao reduzir em 20% o peso do critério dominante."""
    if len(ranked) < 2 or not criteria:
        return "Sem alternativas suficientes para teste de sensibilidade."

    non_vetoed = [ev for ev in ranked if not ev.vetoed]
    if len(non_vetoed) < 2:
        return "Decisão robusta (apenas uma opção atendeu a todos os critérios mínimos)."

    top_criterion = max(criteria, key=lambda c: c.weight)
    adjusted = [
        Criterion(
            name=c.name,
            label=c.label,
            weight=c.weight * 0.8 if c.name == top_criterion.name else c.weight,
            description=c.description,
            min_acceptable=c.min_acceptable,
        )
        for c in criteria
    ]
    weights = normalize_weights(adjusted)

    def _recalc(ev: EvaluationResult) -> float:
        return sum(ev.scores.get(c.name, 5.0) * weights[c.name] for c in adjusted)

    reordered = sorted(non_vetoed, key=_recalc, reverse=True)
    if reordered[0].approach.id == non_vetoed[0].approach.id:
        return (
            f"Robusta: '{non_vetoed[0].approach.id}' mantém a liderança mesmo "
            f"reduzindo o peso de {top_criterion.label} em 20%."
        )
    return (
        f"Sensível a pesos: reduzir {top_criterion.label} em 20% passa a liderança "
        f"para '{reordered[0].approach.id}' ({reordered[0].approach.name})."
    )
