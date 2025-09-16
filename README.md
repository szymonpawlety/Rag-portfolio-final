# 📚 RAG Portfolio System

System Retrieval-Augmented Generation (RAG) do analizy dokumentów z wykorzystaniem lokalnego modelu LLM.

## ✨ Funkcjonalności

- 🔍 **Inteligentne wyszukiwanie** w dokumentach PDF, TXT, MD, DOCX
- 🤖 **Lokalny LLM** (Ollama) - działa offline, bez kosztów
- 📊 **Baza wektorowa** ChromaDB do semantycznego wyszukiwania
- 🛡️ **Zabezpieczenia**: maskowanie PII, wykrywanie halucynacji
- 🎯 **Reranking** dokumentów dla lepszej precyzji
- 💻 **Interfejs webowy** w Streamlit

## 🚀 Instalacja

### 1. Klonowanie repozytorium
```bash
git clone https://github.com/szymonpawlety/Rag-portfolio-final.git
cd Rag-portfolio-final
```

### 2. Tworzenie środowiska wirtualnego
```bash
python -m venv venv
.\venv\Scripts\Activate.ps1  # Windows
source venv/bin/activate      # Linux/Mac
```

### 3. Instalacja zależności
```bash
pip install -r requirements.txt
```

### 4. Instalacja Ollama
- Pobierz z [ollama.ai](https://ollama.ai)
- Zainstaluj model: `ollama pull llama3.1:8b`

### 5. Konfiguracja
```bash
cp env_example.sh .env
# Edytuj .env według potrzeb
```

## 📖 Użycie

### 1. Dodaj dokumenty
Umieść pliki (PDF, TXT, MD, DOCX) w folderze `data/`

### 2. Indeksowanie dokumentów
```bash
python app/ingest.py
```

### 3. Uruchom aplikację
```bash
python -m streamlit run app/ui.py
```

Otwórz http://localhost:8501 w przeglądarce

## 🏗️ Struktura projektu

```
rag-portfolio-final/
├── app/
│   ├── config.py          # Konfiguracja systemu
│   ├── ingest.py          # Indeksowanie dokumentów
│   ├── rag_chain.py       # Główna logika RAG
│   └── ui.py              # Interfejs Streamlit
├── data/                  # Dokumenty do analizy
├── chroma_db/             # Baza wektorowa (generowana)
├── requirements.txt       # Zależności Python
└── .env                   # Zmienne środowiskowe
```

## 🛠️ Technologie

- **LangChain** - framework dla LLM
- **ChromaDB** - wektorowa baza danych
- **Streamlit** - interfejs webowy
- **Ollama** - lokalny LLM
- **Sentence Transformers** - embeddingi
- **Cross-Encoder** - reranking

## 📊 Przykładowe pytania

- "O czym są dokumenty w bazie?"
- "Jakie są wymagania techniczne?"
- "Podsumuj najważniejsze informacje"
- "Jakie technologie są używane?"

## 🤝 Autor

Szymon Pawlety - [GitHub](https://github.com/szymonpawlety)

## 📄 Licencja

Ten projekt jest open source - możesz go używać do nauki i własnych projektów.