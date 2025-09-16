"""
System ewaluacji jakości RAG.

DLACZEGO ewaluacja:
- Monitoring jakości systemu w produkcji
- Regression testing przy zmianach konfiguracji
- Benchmarking różnych modeli/parametrów
- Continuous improvement przez tracking metryk
"""

import json
import logging
import time
from pathlib import Path
from typing import List, Dict, Any, Tuple
from dataclasses import dataclass, asdict
import statistics

from rag_chain import create_rag_chain, RAGResponse
from config import config, validate_config


# Konfiguracja loggingu
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class EvaluationQuestion:
    """
    Struktura pytania ewaluacyjnego.
    
    DLACZEGO strukturalne: type safety, łatwe dodawanie
    nowych typów pytań, jasna dokumentacja.
    """
    question: str
    expected_topics: List[str]  # Tematy które powinny być w odpowiedzi
    question_type: str  # 'factual', 'summary', 'procedural', etc.
    difficulty: str  # 'easy', 'medium', 'hard'


@dataclass
class EvaluationResult:
    """Wynik ewaluacji pojedynczego pytania."""
    question: str
    answer: str
    response_time_ms: float
    confidence_score: float
    source_count: int
    hallucination_detected: bool
    topic_coverage_score: float  # Ile z expected_topics zostało pokrytych
    answer_length: int
    has_sources: bool


@dataclass
class EvaluationSummary:
    """Podsumowanie całej ewaluacji."""
    total_questions: int
    avg_response_time_ms: float
    avg_confidence_score: float
    avg_topic_coverage: float
    hallucination_rate: float
    questions_with_sources_rate: float
    avg_answer_length: int
    precision_at_k: Dict[int, float]  # Precision@1, @3, @5
    pass_rate: float  # Odsetek pytań z confidence > threshold