"""Janus Jam — Agente de avaliação estratégica e definição da melhor abordagem."""

from janus.agent import JanusAgent
from janus.env import load_dotenv
from janus.history import list_reports, load_report, save_report
from janus.models import (
    DEFAULT_CRITERIA,
    PROFILES,
    Approach,
    Criterion,
    DecisionReport,
    EvaluationResult,
    ProblemContext,
    get_profile_criteria,
)
from janus.providers import (
    LLMProvider,
    MockProvider,
    OllamaProvider,
    OpenAICompatibleProvider,
)
from janus.scoring import sensitivity_sweep

__all__ = [
    "Approach",
    "Criterion",
    "DEFAULT_CRITERIA",
    "DecisionReport",
    "EvaluationResult",
    "JanusAgent",
    "LLMProvider",
    "MockProvider",
    "OllamaProvider",
    "OpenAICompatibleProvider",
    "PROFILES",
    "ProblemContext",
    "get_profile_criteria",
    "list_reports",
    "load_dotenv",
    "load_report",
    "save_report",
    "sensitivity_sweep",
]

__version__ = "1.0.0"
