"""
Streamlit UI dla systemu RAG.

DLACZEGO Streamlit: szybkie prototypowanie, built-in session state,
łatwe deployment, dobre dla internal tools.
"""

import streamlit as st
import time
from pathlib import Path
from typing import Optional

# POPRAWIONE: relative imports
try:
    from .rag_chain import create_rag_chain, RAGResponse
    from .config import config, validate_config
except ImportError:
    # Fallback dla uruchamiania standalone
    import sys
    from pathlib import Path
    sys.path.append(str(Path(__file__).parent.parent))
    from app.rag_chain import create_rag_chain, RAGResponse
    from config import config, validate_config


# Konfiguracja strony
st.set_page_config(
    page_title="RAG Portfolio System",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded"
)


@st.cache_resource
def initialize_rag_chain():
    """
    Inicjalizuj RAG Chain z cache dla wydajności.
    
    DLACZEGO cache: inicjalizacja może trwać kilka sekund,
    cache zapewnia że robi się to tylko raz.
    """
    try:
        validate_config()
        return create_rag_chain()
    except Exception as e:
        st.error(f"Błąd inicjalizacji systemu RAG: {e}")
        return None


def display_sidebar():
    """
    Wyświetl sidebar z informacjami o systemie.
    
    DLACZEGO sidebar: dodatkowe informacje nie zakłócają głównego flow,
    ale są dostępne dla power users.
    """
    with st.sidebar:
        st.header("ℹ️ Informacje o systemie")
        
        # Konfiguracja
        st.subheader("Konfiguracja")
        st.write(f"**LLM Provider:** {config.PROVIDER}")
        st.write(f"**Model:** {config.OLLAMA_MODEL}")
        st.write(f"**Model embeddingów:** {config.EMBEDDING_MODEL.split('/')[-1]}")
        st.write(f"**Retriever K:** {config.RETRIEVER_K}")
        st.write(f"**MMR Lambda:** {config.RETRIEVER_LAMBDA}")
        
        # Guardrails
        st.subheader("Zabezpieczenia")
        if config.ENABLE_HALLUCINATION_GUARD:
            st.write("✅ Ochrona przed halucynacjami")
        if config.ENABLE_PII_MASKING:
            st.write("✅ Maskowanie danych osobowych")
        if config.ENABLE_CONTENT_FILTERING:
            st.write("✅ Filtrowanie sekcji dokumentów")
        
        # Statystyki indeksu
        st.subheader("Statystyki indeksu")
        
        # Sprawdź czy istnieje baza wektorowa
        if config.CHROMA_DB_DIR.exists():
            try:
                # Spróbuj pobrać podstawowe info z vector store
                rag_chain = st.session_state.get('rag_chain')
                if rag_chain:
                    # Pobierz sample dokumenty żeby oszacować rozmiar
                    sample_docs = rag_chain.vector_store.similarity_search("", k=1)
                    if sample_docs:
                        st.write("✅ Indeks wektorowy załadowany")
                        
                        # Sprawdź pliki w data directory
                        data_files = list(config.DATA_DIR.rglob("*"))
                        supported_files = [
                            f for f in data_files 
                            if f.suffix.lower() in {'.md', '.pdf', '.txt', '.docx'} and f.is_file()
                        ]
                        st.write(f"**Pliki źródłowe:** {len(supported_files)}")
                    else:
                        st.write("⚠️ Indeks pusty")
                else:
                    st.write("⚠️ Nie można sprawdzić indeksu")
            except Exception:
                st.write("⚠️ Błąd sprawdzania indeksu")
        else:
            st.write("❌ Brak indeksu wektorowego")
            st.write("Uruchom: `python app/ingest.py`")
        
        # Instrukcje
        st.subheader("📖 Instrukcje")
        st.markdown("""
        1. **Indeksowanie:** Umieść pliki w folderze `data/` i uruchom `python app/ingest.py`
        2. **Obsługiwane formaty:** .md, .pdf, .txt, .docx
        3. **Zadawanie pytań:** Wpisz pytanie i naciśnij Enter lub kliknij przycisk
        4. **Źródła:** System zawsze wskazuje pliki źródłowe
        """)


def display_response(response: RAGResponse):
    """
    Wyświetl odpowiedź z systemu RAG.
    
    DLACZEGO structured display: ułatwia analizę odpowiedzi,
    debugging i budowanie zaufania użytkownika.
    """
    # Główna odpowiedź
    st.markdown("### 💬 Odpowiedź")
    
    # Wskaźnik pewności
    if response.confidence_score < config.UNKNOWN_ANSWER_THRESHOLD:
        st.warning("⚠️ Niska pewność odpowiedzi - może być oparta na ograniczonych informacjach")
    
    # Odpowiedź w ładnym formacie
    st.markdown(response.answer)
    
    # Metadata w expandable sekcji
    with st.expander("🔍 Szczegóły techniczne", expanded=False):
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Pewność", f"{response.confidence_score:.1%}")
        
        with col2:
            st.metric("Czas odpowiedzi", f"{response.processing_time_ms:.0f}ms")
        
        with col3:
            hallucination_status = "❌ Wykryto" if response.is_hallucination_detected else "✅ OK"
            st.metric("Halucynacja", hallucination_status)
        
        with col4:
            filtering_status = "✅ Aktywne" if config.ENABLE_CONTENT_FILTERING else "❌ Wyłączone"
            st.metric("Filtrowanie", filtering_status)
    
    # Źródła
    if response.source_documents:
        st.markdown("### 📚 Źródła")
        
        # Grupuj według plików
        files_dict = {}
        for doc in response.source_documents:
            filename = doc['filename']
            if filename not in files_dict:
                files_dict[filename] = []
            files_dict[filename].append(doc)
        
        # Wyświetl każdy plik
        for filename, docs in files_dict.items():
            avg_relevance = sum(doc.get('relevance_score', 0) for doc in docs) / len(docs)
            relevance_indicator = f" (relevance: {avg_relevance:.2f})" if avg_relevance > 0 else ""
            
            with st.expander(f"📄 {filename}{relevance_indicator} ({len(docs)} fragmentów)", expanded=False):
                for i, doc in enumerate(docs, 1):
                    st.markdown(f"**Fragment {i}:**")
                    if 'relevance_score' in doc and doc['relevance_score'] > 0:
                        st.caption(f"Relevance score: {doc['relevance_score']:.2f}")
                    st.text(doc['content_preview'])
                    st.markdown("---")
    else:
        st.warning("Brak dokumentów źródłowych")


def display_example_questions():
    """
    Wyświetl przykładowe pytania jako inspirację.
    
    DLACZEGO przykłady: ułatwiają onboarding nowych użytkowników,
    pokazują capabilities systemu.
    """
    st.markdown("### 💡 Przykładowe pytania")
    
    example_questions = [
        "O czym są dokumenty w bazie?",
        "Jakie są główne tematy poruszane w dokumentach?",
        "Podsumuj najważniejsze informacje",
        "Czy są jakieś procedury opisane w dokumentach?",
        "Jakie są kluczowe daty lub terminy?"
    ]
    
    cols = st.columns(len(example_questions))
    for i, question in enumerate(example_questions):
        with cols[i]:
            if st.button(question, key=f"example_{i}", use_container_width=True):
                st.session_state.query_input = question
                st.rerun()


def main():
    """Główna funkcja UI."""
    
    # Tytuł
    st.title("📚 RAG Portfolio System")
    st.markdown("Zadawaj pytania o swoje dokumenty i otrzymuj odpowiedzi z podaniem źródeł.")
    
    # Sidebar
    display_sidebar()
    
    # Inicjalizuj RAG Chain
    if 'rag_chain' not in st.session_state:
        with st.spinner("Inicjalizuję system RAG..."):
            rag_chain = initialize_rag_chain()
            if rag_chain:
                st.session_state.rag_chain = rag_chain
                st.success("✅ System RAG gotowy!")
            else:
                st.error("❌ Nie można zainicjalizować systemu RAG")
                st.stop()
    
    rag_chain = st.session_state.rag_chain
    
    # Sprawdź czy indeks istnieje
    if not config.CHROMA_DB_DIR.exists() or not any(config.CHROMA_DB_DIR.iterdir()):
        st.error("""
        ❌ **Brak indeksu wektorowego!**
        
        Aby korzystać z systemu:
        1. Umieść pliki (.md, .pdf, .txt, .docx) w folderze `data/`
        2. Uruchom indeksowanie: `python app/ingest.py`
        3. Odśwież tę stronę
        """)
        st.stop()
    
    # Interface do zadawania pytań
    st.markdown("### ❓ Zadaj pytanie")
    
    # Input z session state dla persistence
    if 'query_input' not in st.session_state:
        st.session_state.query_input = ""
    
    # Kolumny dla layout
    col1, col2 = st.columns([4, 1])
    
    with col1:
        query = st.text_input(
            "Twoje pytanie:",
            value=st.session_state.query_input,
            placeholder="Np. O czym są dokumenty w bazie?",
            key="query_text_input"
        )
    
    with col2:
        st.markdown("<br>", unsafe_allow_html=True)  # Spacer
        ask_button = st.button("🔍 Zapytaj", type="primary", use_container_width=True)
    
    # Aktualizuj session state
    if query != st.session_state.query_input:
        st.session_state.query_input = query
    
    # Przykładowe pytania
    if not query:
        display_example_questions()
    
    # Przetwórz pytanie
    if (ask_button or query) and query.strip():
        query = query.strip()
        
        # Wyczyść poprzednie wyniki jeśli nowe pytanie
        if 'last_query' not in st.session_state or st.session_state.last_query != query:
            st.session_state.last_response = None
        
        st.session_state.last_query = query
        
        # Pokaż pytanie
        st.markdown(f"**Pytanie:** {query}")
        
        # Sprawdź czy mamy cached response
        if st.session_state.get('last_response') is None:
            # Przetwórz pytanie
            with st.spinner("🤔 Szukam odpowiedzi..."):
                try:
                    response = rag_chain.ask(query)
                    st.session_state.last_response = response
                except Exception as e:
                    st.error(f"Błąd podczas przetwarzania pytania: {e}")
                    st.stop()
        
        # Wyświetl odpowiedź
        response = st.session_state.last_response
        if response:
            display_response(response)
    
    # Footer
    st.markdown("---")
    st.markdown("""
    <div style='text-align: center; color: #666;'>
        RAG Portfolio System | 
        Obsługiwane formaty: MD, PDF, TXT, DOCX | 
        <a href='https://github.com' target='_blank'>Dokumentacja</a>
    </div>
    """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()
