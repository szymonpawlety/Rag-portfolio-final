# 🔍 CV/JD RAG System

Inteligentny system Retrieval-Augmented Generation do analizy CV i opisów stanowisk (Job Descriptions) z zaawansowanym filtrowaniem i rerankingiem.

## ✨ Główne funkcjonalności

- **🔄 Multi-provider LLM** - Ollama (lokalny), OpenAI, Anthropic
- **📚 Intelligent document processing** - Tylko pliki CV (`cv_*`) i JD (`jd_*`)
- **🎯 Advanced retrieval** - MMR + Cross-encoder reranking + Content filtering
- **🛡️ Smart guardrails** - Filtrowanie sekcji, PII masking, "nie wiem" responses
- **📊 Built-in evaluation** - Ragas/DeepEval metrics z automatycznymi raportami
- **🖥️ Clean UI** - Streamlit interface z provider switching
- **⚡ Production-ready** - Incremental indexing, comprehensive testing

## 🚀 Instalacja (Windows PowerShell)

### 1. Przygotowanie środowiska

```powershell
# Sklonuj/pobierz projekt
git clone <repo-url>
cd cv-jd-rag-system

# Utwórz środowisko wirtualne
python -m venv venv

# Aktywuj środowisko
.\venv\Scripts\Activate.ps1

# Zainstaluj zależności
pip install -r requirements.txt
```

### 2. Konfiguracja

```powershell
# Skopiuj przykładową konfigurację
Copy-Item .env.example .env

# Edytuj .env w notatniku
notepad .env
```

## ⚙️ Konfiguracja providerów

### Opcja A: Ollama (zalecana - lokalny, darmowy)

```powershell
# Pobierz Ollama z https://ollama.ai
# Zainstaluj model
ollama pull llama3.2:3b

# Sprawdź dostępne modele
ollama list

# Sprawdź czy serwer działa
curl http://localhost:11434/api/version
```

W `.env`:
```bash
PROVIDER=ollama
OLLAMA_MODEL=llama3.2:3b
```

### Opcja B: OpenAI

W `.env`:
```bash
PROVIDER=openai
OPENAI_API_KEY=sk-your-key-here
```

### Opcja C: Anthropic

W `.env`:
```bash
PROVIDER=anthropic
ANTHROPIC_API_KEY=sk-ant-your-key-here
```

## 📁 Dodawanie dokumentów

### Struktura plików

```
./data/
├── cv_jan_kowalski.pdf           # ✅ CV kandydata
├── cv_anna_nowak.md              # ✅ CV w markdown
├── jd_python_developer.pdf       # ✅ Opis stanowiska
├── jd_senior_fullstack.txt       # ✅ JD w txt
├── random_document.pdf           # ❌ Ignorowany (brak prefiksu)
└── benefits_company.md           # ❌ Ignorowany (zły prefiks)
```

### Obsługiwane formaty

- **📄 PDF** - Skanowane i tekstowe dokumenty
- **📝 Markdown** - `.md` files z formatowaniem
- **📃 Text** - Plain text `.txt` files

### Nazewnictwo plików

**CV kandydatów:**
- ✅ `cv_jan_kowalski.pdf`
- ✅ `cv_senior_python_dev.md`
- ✅ `cv_anna_2024.txt`

**Job Descriptions:**
- ✅ `jd_python_developer.pdf`
- ✅ `jd_senior_fullstack_remote.md`
- ✅ `jd_data_scientist.txt`

## 🔄 Uruchomienie systemu

### 1. Indeksowanie dokumentów

```powershell
# Umieść pliki CV/JD w folderze ./data/
# Uruchom indeksowanie
python app/ingest.py
```

**Przykładowy output:**
```
🚀 Rozpoczynam indeksowanie dokumentów CV/JD...
INFO - ✓ cv_jan_kowalski.pdf: 8 chunków
INFO - ✓ jd_python_dev.md: 6 chunków
INFO - ✓ cv_anna_nowak.pdf: 12 chunków

==================================================
🔍 PODSUMOWANIE INDEKSOWANIA CV/JD
==================================================
📁 Pliki znalezione:     5
✅ Pliki przetworzone:   3
⏭️  Pliki pominięte:      2 (bez zmian)
📝 Łączna liczba chunków: 26
⏱️  Czas przetwarzania:   4.2s
==================================================
✨ Indeksowanie zakończone pomyślnie!
```

### 2. Uruchomienie interfejsu

```powershell
# Uruchom Streamlit UI
python -m streamlit run app/ui.py

# Otwórz http://localhost:8501 w przeglądarce
```

### 3. Zmiana providera

**W UI (Sidebar):**
- Wybierz provider z dropdown (Ollama/OpenAI/Anthropic)
- Wprowadź API key jeśli potrzeba
- System automatycznie przełączy się

**Przez environment:**
```powershell
# Przełącz na OpenAI
$env:PROVIDER="openai"
$env:OPENAI_API_KEY="sk-your-key"

# Przełącz na Anthropic
$env:PROVIDER="anthropic" 
$env:ANTHROPIC_API_KEY="sk-ant-your-key"

# Powrót do Ollama
$env:PROVIDER="ollama"
```

## 🎯 Korzystanie z systemu

### Przykładowe pytania

**Wymagania techniczne:**
- "Jakie są wymagania techniczne dla programisty Python?"
- "Czy wymagana jest znajomość Docker?"
- "Jakie frameworki webowe są potrzebne?"

**Doświadczenie:**
- "Ile lat doświadczenia jest wymagane?"
- "Czy potrzebne jest doświadczenie w startupach?"

**Umiejętności:**
- "Jakie umiejętności miękkie są ważne?"
- "Czy wymagana jest znajomość angielskiego?"

**Porównania:**
- "Porównaj wymagania między stanowiskami Python i Java"
- "Które CV najlepiej pasuje do stanowiska senior developer?"

### Interpretacja "Źródeł"

System zawsze pokazuje źródła swoich odpowiedzi:

```
📚 Źródła

┌─────────────────────────────────┐
│ 👤 cv_jan_kowalski.pdf         │
│ "Python 5+ lat, Django, React, │
│  PostgreSQL, Docker..."         │
└─────────────────────────────────┘

┌─────────────────────────────────┐
│ 💼 jd_senior_python.pdf        │
│ "Wymagania: Python 3.8+,       │
│  Django/Flask, SQL..."          │
└─────────────────────────────────┘
```

**Ikony źródeł:**
- 👤 **CV** - Fragmenty z CV kandydatów  
- 💼 **JD** - Fragmenty z opisów stanowisk
- 📄 **Other** - Inne dokumenty

**Co oznaczają źródła:**
- **Snippet** - Najrelevantniejszy fragment dokumentu
- **Liczba źródeł** - Im więcej, tym pewniejsza odpowiedź
- **Brak źródeł** - System odpowie "Nie wiem"

### Guardrails systemu

**System automatycznie:**
- ✅ **Filtruje sekcje** - Priorytetyzuje wymagania nad benefitami
- ✅ **Maskuje PII** - Email/telefony → `***`
- ✅ **Mówi "nie wiem"** - Gdy brak odpowiednich źródeł
- ✅ **Cytuje źródła** - Transparency i weryfikowalność

## 📊 Ewaluacja systemu

### Uruchomienie ewaluacji

```powershell
# Uruchom pełną ewaluację z Ragas/DeepEval
python app/eval_rag.py
```

**Output:**
```
🚀 Rozpoczynam pełną ewaluację RAG systemu...
INFO - Wygenerowano 20 test cases
INFO - Uruchamiam ewaluację Ragas...
INFO - Uruchamiam ewaluację DeepEval...

✅ Ewaluacja zakończona pomyślnie!
📄 Raport dostępny w: eval/report.md
📊 Overall Score: 0.847 (B)
📊 Average Response Time: 1,250.3ms
```

### Lokalizacja wyników

```
eval/
├── report.md                     # 📄 Główny raport (markdown)
├── results_20240115_143025.json  # 📊 Szczegółowe wyniki (JSON)
└── ...                          # 📈 Historyczne raporty
```

### Interpretacja raportu

**Overall Score:**
- **A (0.9+)** - Excellent performance
- **B (0.8-0.9)** - Good performance  
- **C (0.7-0.8)** - Acceptable performance
- **D (0.6-0.7)** - Needs improvement
- **F (<0.6)** - Poor performance

**Key Metrics:**
- **Faithfulness** - Czy odpowiedzi są zgodne z kontekstem
- **Answer Relevancy** - Czy odpowiedzi są relevantne do pytań
- **Context Precision** - Jakość retrieved dokumentów
- **Response Time** - Szybkość systemu
- **Keyword Coverage** - Pokrycie oczekiwanych terminów

## 🧪 Testowanie

### Uruchomienie testów

```powershell
# Wszystkie testy
pytest tests/ -v

# Testy retrievalu (kluczowe guardrails)
pytest tests/test_retrieval.py -v

# Z coverage
pytest tests/ --cov=app --cov-report=html
```

### Kluczowe testy

1. **Brak źródeł → "nie wiem"** - System nie halucynuje
2. **Benefity ≠ Wymagania** - Filtrowanie sekcji działa
3. **Edge cases** - Obsługa błędów i nietypowych queries

## 🛠️ Troubleshooting

### "Connection refused" z Ollama

```powershell
# Sprawdź czy Ollama działa
ollama list

# Uruchom serwer jeśli nie działa
ollama serve

# Sprawdź port
curl http://localhost:11434/api/version
```

### "Brak indeksu wektorowego"

```powershell
# Sprawdź czy folder istnieje
ls app/.chroma

# Jeśli nie - uruchom indeksowanie
python app/ingest.py

# Sprawdź czy są pliki CV/JD w ./data/
ls data/cv_*
ls data/jd_*
```

### Błędy importu

```powershell
# Sprawdź czy virtual env jest aktywny
Get-Command python

# Reinstaluj zależności
pip install -r requirements.txt --upgrade

# Sprawdź specific packages
pip list | Select-String langchain
```

### Wolne odpowiedzi

**W `.env` zmień:**
```bash
# Użyj mniejszego modelu
OLLAMA_MODEL=llama3.2:1b

# Lub przełącz na OpenAI
PROVIDER=openai
```

### Słaba jakość odpowiedzi

1. **Dodaj więcej dokumentów** - System potrzebuje kontekstu
2. **Sprawdź nazewnictwo** - Pliki muszą mieć prefiksy `cv_`/`jd_`
3. **Uruchom ewaluację** - `python app/eval_rag.py` dla szczegółowej analizy
4. **Zmień model** - Spróbuj większego modelu lub innego providera

## 📋 Struktura projektu

```
cv-jd-rag-system/
├── app/
│   ├── ingest.py              # 📥 Indeksowanie CV/JD
│   ├── rag_chain.py           # 🔗 Główna logika RAG
│   ├── ui.py                  # 🖥️ Streamlit interface
│   ├── eval_rag.py            # 📊 System ewaluacji
│   └── .chroma/               # 🗄️ Baza wektorowa (auto-generated)
├── data/                      # 📁 Twoje pliki CV/JD
├── eval/                      # 📈 Raporty ewaluacji
├── tests/                     # 🧪 Testy jednostkowe
├── requirements.txt           # 📦 Zależności Python
├── .env.example              # 🔧 Przykład konfiguracji
└── README.md                 # 📖 Ta dokumentacja
```

## 🔧 Zaawansowana konfiguracja

### Tuning parametrów

W pliku `app/rag_chain.py` można dostosować:

```python
# MMR retrieval
MMR_K = 6              # Liczba dokumentów do zwrócenia
MMR_FETCH_K = 20       # Kandydaci do MMR
MMR_LAMBDA = 0.4       # Balance diversity/relevance

# Chunking (w ingest.py)
CHUNK_SIZE = 900       # Rozmiar chunka
CHUNK_OVERLAP = 135    # Nakładanie chunków
```

### Dodanie nowych formatów

W `app/ingest.py` dodaj do `self.loaders`:

```python
self.loaders = {
    '.pdf': PyPDFLoader,
    '.md': UnstructuredMarkdownLoader,
    '.txt': TextLoader,
    '.docx': Docx2txtLoader,  # Dodaj nowy format
}
```

### Custom evaluation metrics

W `app/eval_rag.py` rozszerz `calculate_custom_metrics()`:

```python
def calculate_custom_metrics(self, results):
    # Dodaj własne metryki biznesowe
    custom_score = your_custom_logic(results)
    return {**existing_metrics, 'custom_score': custom_score}
```

## 📈 Monitoring produkcyjny

### Metryki do śledzenia

1. **Response Time** - <3s dla dobrego UX
2. **Source Coverage** - >80% odpowiedzi z źródłami  
3. **Unknown Rate** - 10-20% healthy dla out-of-scope queries
4. **Faithfulness** - >0.8 dla production quality

### Regularne tasks

```powershell
# Cotygodniowa ewaluacja
python app/eval_rag.py

# Miesięczne re-indexing  
python app/ingest.py

# Backup indeksu
Copy-Item -Recurse app/.chroma backup/.chroma_$(Get-Date -Format "yyyyMMdd")
```

## 🤝 Contributing

1. **Fork** projektu
2. **Create feature branch** (`git checkout -b feature/amazing-feature`)
3. **Run tests** (`pytest tests/ -v`)
4. **Commit changes** (`git commit -m 'Add amazing feature'`)
5. **Push to branch** (`git push origin feature/amazing-feature`)
6. **Open Pull Request**

## 📄 Licencja

Ten projekt jest dostępny na licencji MIT. Zobacz `LICENSE` dla szczegółów.

---

**Pytania? Problemy?** Otwórz [GitHub Issue](https://github.com/your-repo/issues) lub sprawdź [troubleshooting](#-troubleshooting) powyżej.

**Miłego używania CV/JD RAG System! 🚀**