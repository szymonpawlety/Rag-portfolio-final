"""
Główna logika RAG Chain z guardrails i rerankingiem.

DLACZEGO ten design:
- Pluggable LLM providers dla elastyczności
- MMR retrieval dla better diversity
- Cross-encoder reranking dla lepszej precyzji
- Guardrails przeciw halucynacjom i dla ochrony danych
- Structured output z metadanymi dla debugging
"""

import re
import logging
import time
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass

from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import RunnablePassthrough
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma
from sentence_transformers import CrossEncoder

# LLM providers
from langchain_ollama import OllamaLLM
# Zakomentowane - używamy tylko Ollama
# from langchain_openai import ChatOpenAI
# from langchain_anthropic import ChatAnthropic

# POPRAWIONE: poprawny import
from config import config, get_llm_config


# Konfiguracja loggingu
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class RAGResponse:
    """
    Strukturalna odpowiedź z systemu RAG.
    
    DLACZEGO dataclass: type safety, łatwe debugging,
    jasna struktura danych zwracanych przez system.
    """
    answer: str
    source_documents: List[Dict[str, Any]]
    confidence_score: float
    is_hallucination_detected: bool
    processing_time_ms: float


class PIIMasker:
    """
    Klasa do maskowania danych osobowych (PII) w odpowiedziach.
    
    DLACZEGO osobna klasa: separacja odpowiedzialności,
    łatwe dodawanie nowych wzorców PII, testowanie.
    """
    
    def __init__(self):
        """Inicjalizuj z wzorcami PII."""
        # DLACZEGO te wzorce: pokrywają najczęstsze polskie formaty PII
        self.patterns = {
            'email': re.compile(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'),
            'phone': re.compile(r'(?:\+48\s?)?(?:\d{3}[-\s]?\d{3}[-\s]?\d{3}|\d{2}[-\s]?\d{3}[-\s]?\d{2}[-\s]?\d{2})'),
            'pesel': re.compile(r'\b\d{11}\b'),  # PESEL ma 11 cyfr
            'nip': re.compile(r'\b\d{3}[-\s]?\d{3}[-\s]?\d{2}[-\s]?\d{2}\b'),  # NIP format
        }
    
    def mask_pii(self, text: str) -> str:
        """
        Maskuj dane osobowe w tekście.
        
        DLACZEGO maskowanie a nie usuwanie: zachowuje kontekst
        i strukturę odpowiedzi dla użytkownika.
        """
        if not config.ENABLE_PII_MASKING:
            return text
        
        masked_text = text
        
        # Maskuj każdy typ PII
        for pii_type, pattern in self.patterns.items():
            if pii_type == 'email':
                masked_text = pattern.sub('[EMAIL]', masked_text)
            elif pii_type == 'phone':
                masked_text = pattern.sub('[TELEFON]', masked_text)
            elif pii_type == 'pesel':
                masked_text = pattern.sub('[PESEL]', masked_text)
            elif pii_type == 'nip':
                masked_text = pattern.sub('[NIP]', masked_text)
        
        return masked_text


class HallucinationGuard:
    """
    System ochrony przed halucynacjami.
    
    DLACZEGO osobna klasa: złożona logika wykrywania halucynacji
    wymaga enkapsulacji i łatwego testowania.
    """
    
    def __init__(self):
        """Inicjalizuj guard z konfiguracją."""
        self.unknown_phrases = [
            "nie wiem",
            "nie mam informacji",
            "brak danych",
            "nie mogę odpowiedzieć",
            "nie posiadam wiedzy",
            "nie znajduje się w moich danych"
        ]
    
    def check_context_overlap(self, answer: str, context_docs: List[Document]) -> float:
        """
        Sprawdź jak bardzo odpowiedź pokrywa się z kontekstem.
        
        DLACZEGO overlap: miara tego czy model odpowiada na podstawie
        dostarczonych dokumentów czy generuje własną wiedzę.
        
        Returns:
            Confidence score (0-1) gdzie 1 = pełne pokrycie z kontekstem
        """
        if not context_docs:
            return 0.0
        
        # Połącz wszystkie konteksty
        combined_context = " ".join([doc.page_content for doc in context_docs])
        
        # Podziel na słowa i usuń znaki interpunkcyjne
        answer_words = set(re.findall(r'\b\w+\b', answer.lower()))
        context_words = set(re.findall(r'\b\w+\b', combined_context.lower()))
        
        # Usuń stop words (bardzo podstawowe)
        stop_words = {'i', 'a', 'w', 'na', 'z', 'o', 'do', 'ze', 'że', 'się', 'to', 'jest', 'są'}
        answer_words -= stop_words
        context_words -= stop_words
        
        if not answer_words:
            return 0.0
        
        # Oblicz overlap
        overlap = len(answer_words.intersection(context_words))
        total_answer_words = len(answer_words)
        
        confidence = overlap / total_answer_words
        return min(confidence, 1.0)
    
    def is_hallucination(self, answer: str, context_docs: List[Document]) -> Tuple[bool, float]:
        """
        Sprawdź czy odpowiedź to potencjalna halucynacja.
        
        Returns:
            (is_hallucination, confidence_score)
        """
        if not config.ENABLE_HALLUCINATION_GUARD:
            return False, 1.0
        
        # Sprawdź czy model sam przyznaje się do braku wiedzy
        answer_lower = answer.lower()
        for phrase in self.unknown_phrases:
            if phrase in answer_lower:
                return False, 1.0  # Model uczciwie mówi że nie wie
        
        # Oblicz confidence na podstawie overlap z kontekstem
        confidence = self.check_context_overlap(answer, context_docs)
        
        # Jeśli confidence poniżej progu - potencjalna halucynacja
        is_hallucination = confidence < config.UNKNOWN_ANSWER_THRESHOLD
        
        logger.info(f"Hallucination check: confidence={confidence:.3f}, threshold={config.UNKNOWN_ANSWER_THRESHOLD}")
        
        return is_hallucination, confidence


class ContentFilter:
    """
    DODANE: Filtr zawartości do priorytetyzacji sekcji dokumentów.
    
    DLACZEGO: HR potrzebuje rozróżnienia między wymaganiami a benefitami,
    system powinien preferować relevantne sekcje dla konkretnych pytań.
    """
    
    def __init__(self):
        """Inicjalizuj filter z keywords."""
        self.requirements_keywords = [
            'wymagania', 'requirements', 'skills', 'umiejętności', 'doświadczenie',
            'experience', 'kwalifikacje', 'znajomość', 'knowledge', 'python',
            'django', 'javascript', 'sql', 'git', 'docker', 'aws'
        ]
        self.benefits_keywords = [
            'benefity', 'benefits', 'oferujemy', 'perks', 'ubezpieczenie',
            'insurance', 'karta sportowa', 'multisport', 'urlop', 'vacation',
            'prywatna opieka', 'lunch', 'parking', 'elastyczne godziny'
        ]
    
    def calculate_relevance_score(self, content: str) -> float:
        """
        Oblicz score relevance dla contentu based on keywords.
        
        DLACZEGO scoring: objective way to prioritize content sections,
        requirements > benefits dla większości HR queries.
        """
        content_lower = content.lower()
        
        # Count requirements keywords (higher weight)
        req_count = sum(1 for keyword in self.requirements_keywords if keyword in content_lower)
        benefits_count = sum(1 for keyword in self.benefits_keywords if keyword in content_lower)
        
        # Requirements have 2x weight
        total_score = (req_count * 2) + benefits_count
        max_possible = len(self.requirements_keywords) * 2 + len(self.benefits_keywords)
        
        return min(total_score / max_possible, 1.0) if max_possible > 0 else 0.0
    
    def filter_documents(self, documents: List[Document], min_score: float = None) -> List[Document]:
        """
        Filtruj dokumenty po relevance score.
        
        DLACZEGO filtering: remove low-quality/irrelevant content,
        focus LLM attention on most important sections.
        """
        if min_score is None:
            min_score = config.MIN_RELEVANCE_SCORE
        
        if not config.ENABLE_CONTENT_FILTERING:
            return documents
        
        filtered = []
        for doc in documents:
            score = self.calculate_relevance_score(doc.page_content)
            if score >= min_score:
                # Add score to metadata for debugging
                doc.metadata['relevance_score'] = score
                filtered.append(doc)
        
        # Sort by relevance score (highest first)
        filtered.sort(key=lambda x: x.metadata.get('relevance_score', 0), reverse=True)
        
        return filtered


class LLMFactory:
    """
    Factory do tworzenia LLM providerów.
    
    DLACZEGO factory: enkapsuluje logikę tworzenia różnych LLM,
    łatwe dodawanie nowych providerów.
    """
    
    @staticmethod
    def create_llm():
        """Utwórz LLM na podstawie konfiguracji."""
        llm_config = get_llm_config()
        
        if config.PROVIDER == "ollama":
            return OllamaLLM(
                model=llm_config["model"],
                base_url=llm_config["base_url"],
                temperature=llm_config["temperature"],
            )
        # elif config.PROVIDER == "openai":
        #     return ChatOpenAI(
        #         model=llm_config["model"],
        #         api_key=llm_config["api_key"],
        #         temperature=llm_config["temperature"],
        #     )
        # elif config.PROVIDER == "anthropic":
        #     return ChatAnthropic(
        #         model=llm_config["model"],
        #         api_key=llm_config["api_key"],
        #         temperature=llm_config["temperature"],
        #     )
        else:
            raise ValueError(f"Nieobsługiwany LLM provider: {config.PROVIDER}. Używaj 'ollama'")


class DocumentReranker:
    """
    Reranker dla poprawy jakości retrieved dokumentów.
    
    DLACZEGO reranking: semantic similarity nie zawsze pokrywa się
    z relevance dla konkretnego pytania. Cross-encoder daje lepsze wyniki.
    """
    
    def __init__(self):
        """Inicjalizuj reranker."""
        try:
            self.reranker = CrossEncoder(config.RERANKER_MODEL)
            logger.info(f"Załadowano reranker: {config.RERANKER_MODEL}")
        except Exception as e:
            logger.warning(f"Nie można załadować rerankera {config.RERANKER_MODEL}: {e}")
            self.reranker = None
    
    def rerank_documents(self, query: str, documents: List[Document]) -> List[Document]:
        """
        Przerankuj dokumenty względem zapytania.
        
        DLACZEGO reranking: pierwszy retrieval (embedding similarity) 
        może nie być optymalny dla konkretnego query.
        """
        if not self.reranker or not documents:
            return documents
        
        try:
            # Przygotuj pary (query, document) dla rerankera
            pairs = [(query, doc.page_content) for doc in documents]
            
            # Oblicz scores
            scores = self.reranker.predict(pairs)
            
            # Połącz dokumenty ze scores i posortuj
            doc_scores = list(zip(documents, scores))
            doc_scores.sort(key=lambda x: x[1], reverse=True)
            
            # Zwróć posortowane dokumenty
            reranked_docs = [doc for doc, score in doc_scores]
            
            logger.info(f"Przeranowano {len(documents)} dokumentów")
            return reranked_docs
            
        except Exception as e:
            logger.warning(f"Błąd podczas rerankingu: {e}")
            return documents


class RAGChain:
    """
    DODANE: Główna klasa RAG Chain orchestrująca cały pipeline.
    
    DLACZEGO klasa: enkapsuluje state i konfigurację,
    umożliwia łatwe testowanie i dependency injection.
    """
    
    def __init__(self):
        """Inicjalizuj RAG Chain."""
        self.embeddings = HuggingFaceEmbeddings(
            model_name=config.EMBEDDING_MODEL,
            model_kwargs={'device': 'cpu'},
            encode_kwargs={'normalize_embeddings': True}
        )
        
        self.vector_store = Chroma(
            collection_name="rag_documents",
            embedding_function=self.embeddings,
            persist_directory=str(config.CHROMA_DB_DIR)
        )
        
        # Skonfiguruj retriever z MMR
        # DLACZEGO MMR: balance między relevance a diversity
        self.retriever = self.vector_store.as_retriever(
            search_type="mmr",
            search_kwargs={
                "k": config.RETRIEVER_K,
                "fetch_k": config.RETRIEVER_FETCH_K,
                "lambda_mult": config.RETRIEVER_LAMBDA
            }
        )
        
        self.llm = LLMFactory.create_llm()
        self.reranker = DocumentReranker()
        self.content_filter = ContentFilter()
        self.hallucination_guard = HallucinationGuard()
        self.pii_masker = PIIMasker()
        
        # Prompt template - POPRAWIONE: mniej restrykcyjny
        self.prompt_template = ChatPromptTemplate.from_messages([
            ("system", """Jesteś pomocnym asystentem AI odpowiadającym na pytania na podstawie dostarczonych dokumentów.

Odpowiadaj na podstawie KONTEKSTU poniżej. Jeśli informacja znajduje się w kontekście, użyj jej do odpowiedzi.
Jeśli pytanie wykracza poza kontekst, powiedz że nie masz informacji.

KONTEKST:
{context}

Odpowiadaj rzeczowo i pomocnie po polsku."""),
            ("human", "{question}")
        ])
        
        # Zbuduj chain - POPRAWIONE: używamy lambda zamiast metody
        self.chain = (
            {"context": lambda x: self._format_docs(x.get("docs", [])), "question": lambda x: x["question"]}
            | self.prompt_template
            | self.llm
            | StrOutputParser()
        )
    
    def _format_docs(self, docs):
        """
        Sformatuj dokumenty do kontekstu.
        
        DLACZEGO formatowanie: LLM potrzebuje structured input
        żeby lepiej rozumieć sources i context.
        """
        # Sprawdź czy docs to lista Documentów czy string
        if isinstance(docs, str):
            return docs
            
        if not docs:
            return "Brak dostępnych dokumentów."
        
        formatted = []
        for i, doc in enumerate(docs, 1):
            # Sprawdź czy to obiekt Document
            if hasattr(doc, 'metadata'):
                source = doc.metadata.get('source_file', 'nieznane źródło')
                content = doc.page_content.strip()
            else:
                # Jeśli to string, użyj go bezpośrednio
                source = 'dokument'
                content = str(doc).strip()
            formatted.append(f"[Dokument {i} - {source}]\n{content}\n")
        
        return "\n".join(formatted)
    
    def retrieve_documents(self, query: str) -> List[Document]:
        """
        Pobierz i przerankuj dokumenty dla zapytania.
        
        DLACZEGO osobna metoda: łatwiejsze testowanie i debugging retrievalu.
        """
        try:
            # Pobierz dokumenty używając MMR
            documents = self.retriever.invoke(query)
            
            if not documents:
                logger.warning(f"Brak dokumentów dla zapytania: {query}")
                return []
            
            # Filtruj dokumenty (content filtering)
            filtered_docs = self.content_filter.filter_documents(documents)
            
            # Przerankuj dokumenty
            reranked_docs = self.reranker.rerank_documents(query, filtered_docs)
            
            logger.info(f"Pobrano {len(reranked_docs)} dokumentów dla zapytania")
            return reranked_docs
            
        except Exception as e:
            logger.error(f"Błąd podczas retrieval: {e}")
            return []
    
    def generate_answer(self, query: str, context_docs: List[Document]) -> str:
        """
        Wygeneruj odpowiedź na podstawie dokumentów.
        
        DLACZEGO osobna metoda: separacja retrieval od generation,
        łatwiejsze testing i error handling.
        """
        try:
            if not context_docs:
                return "Nie mam wystarczających informacji w dostarczonych dokumentach, aby odpowiedzieć na to pytanie."
            
            # Przygotuj input dla chain
            formatted_context = self._format_docs(context_docs)
            
            # Generuj odpowiedź
            answer = self.chain.invoke({
                "docs": context_docs,
                "question": query
            })
            
            return answer.strip()
            
        except Exception as e:
            logger.error(f"Błąd podczas generowania odpowiedzi: {e}")
            return "Przepraszam, wystąpił błąd podczas przetwarzania Twojego zapytania."
    
    def ask(self, query: str) -> RAGResponse:
        """
        Główna metoda do zadawania pytań systemowi RAG.
        
        DLACZEGO structured response: łatwiejsze handleowanie w UI,
        debugging, i monitoring systemu.
        """
        start_time = time.time()
        
        try:
            # 1. Retrieve dokumentów
            context_docs = self.retrieve_documents(query)
            
            # 2. Generuj odpowiedź
            raw_answer = self.generate_answer(query, context_docs)
            
            # 3. Sprawdź halucynacje
            is_hallucination, confidence = self.hallucination_guard.is_hallucination(
                raw_answer, context_docs
            )
            
            # 4. Jeśli wykryto halucynację, zwróć standardową odpowiedź
            if is_hallucination:
                final_answer = "Nie mam wystarczających informacji w dostarczonych dokumentach, aby odpowiedzieć na to pytanie."
                confidence = 0.0
            else:
                final_answer = raw_answer
            
            # 5. Maskuj PII
            final_answer = self.pii_masker.mask_pii(final_answer)
            
            # 6. Przygotuj metadata dokumentów źródłowych
            source_docs = []
            for doc in context_docs:
                source_docs.append({
                    'filename': doc.metadata.get('source_file', 'nieznane'),
                    'content_preview': doc.page_content[:200] + "..." if len(doc.page_content) > 200 else doc.page_content,
                    'chunk_id': doc.metadata.get('chunk_id', 0),
                    'file_type': doc.metadata.get('file_type', 'nieznany'),
                    'relevance_score': doc.metadata.get('relevance_score', 0.0)
                })
            
            processing_time = (time.time() - start_time) * 1000
            
            return RAGResponse(
                answer=final_answer,
                source_documents=source_docs,
                confidence_score=confidence,
                is_hallucination_detected=is_hallucination,
                processing_time_ms=processing_time
            )
            
        except Exception as e:
            logger.error(f"Błąd w RAG Chain: {e}")
            processing_time = (time.time() - start_time) * 1000
            
            return RAGResponse(
                answer="Przepraszam, wystąpił błąd podczas przetwarzania Twojego zapytania.",
                source_documents=[],
                confidence_score=0.0,
                is_hallucination_detected=True,
                processing_time_ms=processing_time
            )


def create_rag_chain():
    """Funkcja pomocnicza do tworzenia RAG chain."""
    return RAGChain()