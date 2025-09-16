# CV/JD RAG System - Environment Configuration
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
# - codellama:7b   (specjalizowany w kodzie)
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
# - gpt-3.5-turbo       (tani, podstawowy)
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
# - claude-3-opus-20240229      (najlepsza jakość)
# ANTHROPIC_MODEL=claude-3-haiku-20240307

# =============================================================================
# ADVANCED CONFIGURATION (Opcjonalne)
# =============================================================================

# Parametry chunkingu dokumentów
# CHUNK_SIZE=900           # Rozmiar chunka w znakach (800-1000 tokenów)
# CHUNK_OVERLAP=135        # Nakładanie chunków (120-150 tokenów)

# Parametry MMR retrievalu
# MMR_K=6                  # Liczba dokumentów do zwrócenia
# MMR_FETCH_K=20          # Liczba kandydatów dla MMR
# MMR_LAMBDA=0.4          # Balance diversity/relevance (0-1)

# Content filtering
# MIN_RELEVANCE_SCORE=0.1  # Minimalny score dla filtrowania sekcji

# Guardrails
# ENABLE_PII_MASKING=true          # Maskowanie email/telefon
# ENABLE_CONTENT_FILTERING=true    # Filtrowanie sekcji benefity vs wymagania

# Ewaluacja
# EVAL_DATASET_SIZE=20     # Liczba test cases dla ewaluacji

# =============================================================================
# SETUP INSTRUCTIONS
# =============================================================================

# 1. OLLAMA SETUP (Zalecany):
#    - Pobierz z https://ollama.ai
#    - Zainstaluj: ollama pull llama3.2:3b
#    - Uruchom: ollama serve
#    - Sprawdź: curl http://localhost:11434/api/version

# 2. OPENAI SETUP:
#    - Załóż konto na https://platform.openai.com
#    - Wygeneruj API key w sekcji API Keys
#    - Ustaw PROVIDER=openai i OPENAI_API_KEY

# 3. ANTHROPIC SETUP:
#    - Załóż konto na https://console.anthropic.com
#    - Wygeneruj API key w ustawieniach
#    - Ustaw PROVIDER=anthropic i ANTHROPIC_API_KEY

# =============================================================================
# COST ESTIMATES (USD per 1000 tokens - January 2024)
# =============================================================================

# OLLAMA:    $0.00 (lokalny)
# OpenAI:    $0.0015 (gpt-4o-mini)
# Anthropic: $0.0008 (claude-3-haiku)

# Przykład: 100 pytań × 500 tokenów = 50k tokenów
# - Ollama: $0 
# - OpenAI: $0.075
# - Anthropic: $0.04

# =============================================================================
# PERFORMANCE COMPARISON
# =============================================================================

# Model           Speed    Quality   Cost    Best for
# --------------- -------- --------- ------- -------------------------
# llama3.2:1b     ⭐⭐⭐⭐⭐   ⭐⭐⭐      Free    Development/testing
# llama3.2:3b     ⭐⭐⭐⭐     ⭐⭐⭐⭐     Free    Production (balanced)
# gpt-4o-mini     ⭐⭐⭐⭐     ⭐⭐⭐⭐⭐   $       Production (cloud)
# claude-3-haiku  ⭐⭐⭐⭐⭐   ⭐⭐⭐⭐     $       Production (fast)

# =============================================================================
# TROUBLESHOOTING
# =============================================================================

# Problem: "Connection refused" 
# Solution: ollama serve

# Problem: "API key not found"
# Solution: Sprawdź czy API key jest poprawny i aktywny

# Problem: "Model not found"  
# Solution: ollama pull <model-name>

# Problem: Wolne odpowiedzi
# Solution: Użyj mniejszego modelu (llama3.2:1b)