"""
RAG Portfolio System - Główny pakiet aplikacji.

Ten pakiet zawiera wszystkie komponenty systemu RAG:
- ingest.py: Indeksowanie dokumentów
- rag_chain.py: Główna logika RAG z guardrails
- ui.py: Streamlit interface użytkownika  
- eval_rag.py: System ewaluacji jakości

DLACZEGO ten design:
- Modularność: każdy komponent ma jasno określoną odpowiedzialność
- Testowalność: łatwe unit testing pojedynczych modułów
- Maintainability: zmiany w jednym module nie wpływają na inne
- Pluggability: łatwe dodawanie nowych providerów i formatów
"""

__version__ = "1.0.0"
__author__ = "RAG Portfolio Team" 
__description__ = "Produkcyjny system RAG z guardrails i ewaluacją"

# POPRAWIONE: Eksportuj tylko to co rzeczywiście istnieje
from .rag_chain import (
    RAGChain, 
    create_rag_chain,
    RAGResponse,
    ContentFilter
)
from .ingest import (
    DocumentIngestor, 
    DocumentProcessor,
    IndexManager
)
# Evaluation imports - zakomentowane bo eval_rag ma problemy
# from .eval_rag import (
#     RAGEvaluator,
#     TestDataGenerator
# )

__all__ = [
    # RAG Chain components
    "RAGChain", 
    "create_rag_chain",
    "ContentFilter",
    "RAGResponse",
    
    # Ingestion components
    "DocumentIngestor", 
    "DocumentProcessor",
    "IndexManager"
    
    # Evaluation components - zakomentowane
    # "RAGEvaluator",
    # "TestDataGenerator"
]
