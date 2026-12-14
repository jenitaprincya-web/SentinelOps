from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any, Dict, List


@dataclass(frozen=True)
class TriageContext:
    """Strictly holds REDACTED text and extracted evidence before passing to any AI provider."""

    incident_id: str
    source_type: str
    category: str
    severity: str
    redacted_summary: str
    extracted_evidence: List[str]


@dataclass
class ProviderAnalysis:
    provider_name: str
    likely_causes: List[str]
    troubleshooting_steps: List[str]
    confidence: str
    uncertainty_note: str
    extra: Dict[str, Any]


class TriageProvider(ABC):
    @abstractmethod
    def analyze(self, ctx: TriageContext) -> ProviderAnalysis:
        raise NotImplementedError
