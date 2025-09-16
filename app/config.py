import os
from pathlib import Path

class RAGConfig:
    DATA_DIR = Path("./data")
    CHROMA_DB_DIR = Path("./chroma_db")
    EMBEDDING_MODEL = "sentence-transformers/all-MiniLM-L6-v2"
    RETRIEVER_K = 10  # Zwiększone z 6
    RETRIEVER_FETCH_K = 30  # Zwiększone z 20
    RETRIEVER_LAMBDA = 0.4
    RERANKER_MODEL = "cross-encoder/ms-marco-MiniLM-L-6-v2"
    PROVIDER = "ollama"
    OLLAMA_MODEL = "llama3.1:8b"
    OLLAMA_BASE_URL = "http://localhost:11434"
    ENABLE_HALLUCINATION_GUARD = True
    ENABLE_PII_MASKING = True
    ENABLE_CONTENT_FILTERING = False  # Wyłączone tymczasowo
    UNKNOWN_ANSWER_THRESHOLD = 0.3  # Obniżony próg - było 0.7
    MIN_RELEVANCE_SCORE = 0.1
    CHUNK_SIZE = 1500  # Zwiększone z 1000
    CHUNK_OVERLAP = 300  # Zwiększone z 200
    EVAL_DATASET_SIZE = 20

config = RAGConfig()

def get_llm_config():
    return {
        "model": config.OLLAMA_MODEL,
        "base_url": config.OLLAMA_BASE_URL,
        "temperature": 0.1
    }

def validate_config():
    config.DATA_DIR.mkdir(exist_ok=True)
    config.CHROMA_DB_DIR.mkdir(exist_ok=True)
    print("✓ Config OK")