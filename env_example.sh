# RAG System Configuration
# Skopiuj do .env i uzupełnij potrzebne wartości

# =============================================================================
# LLM PROVIDER CONFIGURATION
# =============================================================================

# Główny provider: ollama (lokalny), openai, anthropic
PROVIDER=ollama

# =============================================================================
# OLLAMA CONFIGURATION (Lokalny, darmowy - zalecany)
# =============================================================================

# Model Ollama - dostępne opcje:
# - llama3.2:1b    (szybki, mniejsza jakość)
# - llama3.2:3b    (balans prędkość/jakość) 
# - llama3.1:8b    (lepsza jakość, wolniejszy)
OLLAMA_MODEL=llama3.2:3b

# URL serwera Ollama (domyślnie localhost)
OLLAMA_BASE_URL=http://localhost:11434

# =============================================================================
# OPENAI CONFIGURATION (Płatny)
# =============================================================================

# API Key z https://platform.openai.com/api-keys
# Wymagany tylko jeśli PROVIDER=openai
# OPENAI_API_KEY=sk-your-openai-api-key-here

# Model OpenAI - dostępne opcje:
# - gpt-4o-mini         (szybki, tani)
# - gpt-4o              (najlepsza jakość)
# OPENAI_MODEL=gpt-4o-mini

# =============================================================================
# ANTHROPIC CONFIGURATION (Płatny) 
# =============================================================================

# API Key z https://console.anthropic.com/
# Wymagany tylko jeśli PROVIDER=anthropic
# ANTHROPIC_API_KEY=sk-ant-your-anthropic-api-key-here

# Model Anthropic - dostępne opcje:
# - claude-3-haiku-20240307     (szybki, tani)
# - claude-3-sonnet-20240229    (balans)
# ANTHROPIC_MODEL=claude-3-haiku-20240307

# =============================================================================
# ADVANCED CONFIGURATION (Opcjonalne)
# =============================================================================

# Parametry chunkingu dokumentów
# CHUNK_SIZE=1000           # Rozmiar chunka w tokenach
# CHUNK_OVERLAP=200         # Nakładanie chunków

# Parametry MMR retrievalu
# RETRIEVER_K=6             # Liczba dokumentów do zwrócenia
# RETRIEVER_FETCH_K=20      # Liczba kandydatów dla MMR
# RETRIEVER_LAMBDA=0.4      # Balance diversity/relevance (0-1)

# Content filtering
# MIN_RELEVANCE_SCORE=0.1           # Minimalny score dla filtrowania sekcji
# ENABLE_CONTENT_FILTERING=true     # Filtrowanie sekcji dokumentów

# Guardrails
# ENABLE_PII_MASKING=true           # Maskowanie email/telefon
# ENABLE_HALLUCINATION_GUARD=true   # Ochrona przed halucynacjami
# UNKNOWN_ANSWER_THRESHOLD=0.7      # Próg pewności dla "nie wiem"

# Ewaluacja
# EVAL_DATASET_SIZE=20      # Liczba test cases dla ewaluacji
