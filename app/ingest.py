"""
System indeksowania dokumentów dla RAG.

DLACZEGO ten design:
- Obsługuje wieloformatowe dokumenty (MD, PDF, TXT, DOCX)
- Inteligentny chunking zachowuje kontekst semantyczny  
- Batch processing dla wydajności
- Incremental indexing - tylko nowe/zmienione pliki
"""

import hashlib
import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional

from langchain.text_splitter import RecursiveCharacterTextSplitter
from langchain_community.document_loaders import (
    PyPDFLoader, 
    UnstructuredMarkdownLoader, 
    TextLoader,
    Docx2txtLoader
)
from langchain_core.documents import Document
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_chroma import Chroma

# POPRAWIONE: relative imports
try:
    from .config import config, validate_config
except ImportError:
    # Fallback dla uruchamiania standalone
    import sys
    from pathlib import Path
    sys.path.append(str(Path(__file__).parent.parent))
    from config import config, validate_config


# Konfiguracja loggingu
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


class DocumentProcessor:
    """
    Procesor dokumentów odpowiedzialny za ładowanie, chunking i embedowanie.
    
    DLACZEGO klasa: enkapsuluje logikę przetwarzania i umożliwia łatwe testowanie.
    """
    
    def __init__(self):
        """Inicjalizuj procesor z odpowiednimi loaderami."""
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=config.CHUNK_SIZE,
            chunk_overlap=config.CHUNK_OVERLAP,
            length_function=len,
            # DLACZEGO te separatory: zachowują strukturę semantyczną
            separators=["\n\n", "\n", " ", ""]
        )
        
        # Mapowanie rozszerzeń do loaderów
        # DLACZEGO dict: O(1) lookup i łatwe dodawanie nowych formatów
        self.loaders = {
            '.pdf': PyPDFLoader,
            '.md': UnstructuredMarkdownLoader,
            '.txt': TextLoader,
            '.docx': Docx2txtLoader,
        }
    
    def load_document(self, file_path: Path) -> List[Document]:
        """
        Załaduj dokument używając odpowiedniego loadera.
        
        DLACZEGO osobna metoda: separacja odpowiedzialności i error handling.
        """
        extension = file_path.suffix.lower()
        
        if extension not in self.loaders:
            raise ValueError(f"Nieobsługiwany format pliku: {extension}")
        
        try:
            loader_class = self.loaders[extension]
            # Specjalna obsługa dla TextLoader - encoding UTF-8 dla polskich znaków
            if extension == '.txt':
                loader = loader_class(str(file_path), encoding='utf-8')
            else:
                loader = loader_class(str(file_path))
            
            documents = loader.load()
            
            # Dodaj metadata o źródle
            for doc in documents:
                doc.metadata.update({
                    'source_file': file_path.name,
                    'file_type': extension,
                    'file_path': str(file_path),
                })
            
            logger.info(f"Załadowano {len(documents)} dokumentów z {file_path}")
            return documents
            
        except Exception as e:
            logger.error(f"Błąd podczas ładowania {file_path}: {str(e)}")
            return []
    
    def chunk_documents(self, documents: List[Document]) -> List[Document]:
        """
        Podziel dokumenty na chunki zachowując metadata.
        
        DLACZEGO chunking: embeddings mają ograniczoną długość kontekstu,
        małe chunki = lepsza precyzja retrievalu.
        """
        chunked_docs = []
        
        for doc in documents:
            chunks = self.text_splitter.split_documents([doc])
            
            # Dodaj informacje o chunku do metadata
            for i, chunk in enumerate(chunks):
                chunk.metadata.update({
                    'chunk_id': i,
                    'total_chunks': len(chunks),
                    'chunk_size': len(chunk.page_content)
                })
            
            chunked_docs.extend(chunks)
        
        logger.info(f"Utworzono {len(chunked_docs)} chunków z {len(documents)} dokumentów")
        return chunked_docs


class IndexManager:
    """
    Manager indeksu wektorowego z obsługą incremental updates.
    
    DLACZEGO incremental: przy dużych korpusach pełne przeindeksowanie
    jest czasochłonne i niepotrzebne.
    """
    
    def __init__(self):
        """Inicjalizuj manager z embeddings i vector store."""
        self.embeddings = HuggingFaceEmbeddings(
            model_name=config.EMBEDDING_MODEL,
            # DLACZEGO te parametry:
            # - device='cpu': compatibility, większość użytkowników nie ma GPU
            # - normalize_embeddings: lepsze wyniki dla similarity search
            model_kwargs={'device': 'cpu'},
            encode_kwargs={'normalize_embeddings': True}
        )
        
        self.vector_store = Chroma(
            collection_name="rag_documents",
            embedding_function=self.embeddings,
            persist_directory=str(config.CHROMA_DB_DIR)
        )
        
        self.index_metadata_file = config.CHROMA_DB_DIR / "index_metadata.json"
        self.file_hashes = self._load_file_hashes()
    
    def _load_file_hashes(self) -> Dict[str, str]:
        """Załaduj hashe plików z poprzedniego indeksowania."""
        if self.index_metadata_file.exists():
            with open(self.index_metadata_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        return {}
    
    def _save_file_hashes(self) -> None:
        """Zapisz hashe plików."""
        with open(self.index_metadata_file, 'w', encoding='utf-8') as f:
            json.dump(self.file_hashes, f, indent=2, ensure_ascii=False)
    
    def _get_file_hash(self, file_path: Path) -> str:
        """
        Oblicz hash pliku do śledzenia zmian.
        
        DLACZEGO MD5: wystarczająco szybki dla naszych celów,
        kolizje są praktycznie niemożliwe dla dokumentów.
        """
        hash_md5 = hashlib.md5()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    
    def _should_reindex_file(self, file_path: Path) -> bool:
        """Sprawdź czy plik wymaga ponownego indeksowania."""
        file_key = str(file_path)
        current_hash = self._get_file_hash(file_path)
        
        if file_key not in self.file_hashes:
            return True
        
        return self.file_hashes[file_key] != current_hash
    
    def remove_file_from_index(self, file_path: Path) -> None:
        """
        Usuń dokumenty pochodzące z konkretnego pliku.
        
        DLACZEGO filtrowanie: przy aktualizacji pliku musimy usunąć
        stare chunki żeby uniknąć duplikatów i outdated content.
        """
        file_key = str(file_path)
        
        # ChromaDB nie ma native support dla usuwania po metadata
        # Musimy pobrać wszystkie dokumenty i filtrować
        try:
            # Pobierz wszystkie dokumenty z tego pliku
            results = self.vector_store.similarity_search(
                "", 
                k=10000,  # Duża liczba żeby pobrać wszystkie
                filter={"file_path": file_key}
            )
            
            if results:
                # Usuń stare dokumenty
                ids_to_delete = []
                collection = self.vector_store._collection
                
                # Pobierz wszystkie ID dla pliku
                all_data = collection.get(where={"file_path": file_key})
                ids_to_delete = all_data["ids"]
                
                if ids_to_delete:
                    collection.delete(ids=ids_to_delete)
                    logger.info(f"Usunięto {len(ids_to_delete)} starych chunków z {file_path}")
                    
        except Exception as e:
            logger.warning(f"Nie można usunąć starych dokumentów z {file_path}: {str(e)}")
    
    def add_documents_to_index(self, documents: List[Document]) -> None:
        """Dodaj dokumenty do indeksu wektorowego."""
        if not documents:
            return
        
        try:
            # DLACZEGO batch add: znacznie szybsze niż pojedyncze dodawanie
            self.vector_store.add_documents(documents)
            logger.info(f"Dodano {len(documents)} dokumentów do indeksu")
            
        except Exception as e:
            logger.error(f"Błąd podczas dodawania dokumentów do indeksu: {str(e)}")
            raise
    
    def update_file_hash(self, file_path: Path) -> None:
        """Zaktualizuj hash pliku po pomyślnym indeksowaniu."""
        file_key = str(file_path)
        self.file_hashes[file_key] = self._get_file_hash(file_path)


class DocumentIngestor:
    """
    Główna klasa orchestrująca proces indeksowania.
    
    DLACZEGO orchestrator: separuje high-level workflow 
    od low-level implementacji.
    """
    
    def __init__(self):
        """Inicjalizuj ingestor z procesorami."""
        self.processor = DocumentProcessor()
        self.index_manager = IndexManager()
    
    def get_files_to_process(self) -> List[Path]:
        """Znajdź wszystkie pliki do przetworzenia."""
        supported_extensions = {'.md', '.pdf', '.txt', '.docx'}
        
        files = []
        for ext in supported_extensions:
            files.extend(config.DATA_DIR.rglob(f"*{ext}"))
        
        # Sortuj dla deterministic order
        return sorted(files)
    
    def ingest_file(self, file_path: Path) -> int:
        """
        Przetwórz pojedynczy plik.
        
        Returns:
            Liczba chunków dodanych do indeksu.
        """
        logger.info(f"Przetwarzanie: {file_path}")
        
        # Sprawdź czy plik wymaga ponownego indeksowania
        if not self.index_manager._should_reindex_file(file_path):
            logger.info(f"Plik {file_path} jest już zaindeksowany i nie zmienił się")
            return 0
        
        try:
            # Usuń stare wersje pliku z indeksu
            self.index_manager.remove_file_from_index(file_path)
            
            # Załaduj i przetwórz dokument
            documents = self.processor.load_document(file_path)
            if not documents:
                logger.warning(f"Nie można załadować dokumentu: {file_path}")
                return 0
            
            # Podziel na chunki
            chunked_docs = self.processor.chunk_documents(documents)
            if not chunked_docs:
                logger.warning(f"Nie utworzono chunków dla: {file_path}")
                return 0
            
            # Dodaj do indeksu
            self.index_manager.add_documents_to_index(chunked_docs)
            
            # Zaktualizuj hash pliku
            self.index_manager.update_file_hash(file_path)
            
            logger.info(f"Pomyślnie przetworzono {file_path}: {len(chunked_docs)} chunków")
            return len(chunked_docs)
            
        except Exception as e:
            logger.error(f"Błąd podczas przetwarzania {file_path}: {str(e)}")
            return 0
    
    def ingest_all(self) -> Dict[str, Any]:
        """
        Przetwórz wszystkie pliki w folderze data.
        
        Returns:
            Statystyki procesu indeksowania.
        """
        files_to_process = self.get_files_to_process()
        
        if not files_to_process:
            logger.warning("Brak plików do przetworzenia!")
            return {
                'total_files': 0,
                'processed_files': 0,
                'total_chunks': 0,
                'errors': 0
            }
        
        stats = {
            'total_files': len(files_to_process),
            'processed_files': 0,
            'total_chunks': 0,
            'errors': 0,
            'processed_file_names': []
        }
        
        logger.info(f"Rozpoczynam indeksowanie {len(files_to_process)} plików...")
        
        for file_path in files_to_process:
            try:
                chunks_added = self.ingest_file(file_path)
                if chunks_added > 0:
                    stats['processed_files'] += 1
                    stats['total_chunks'] += chunks_added
                    stats['processed_file_names'].append(file_path.name)
                
            except Exception as e:
                logger.error(f"Błąd krytyczny podczas przetwarzania {file_path}: {str(e)}")
                stats['errors'] += 1
        
        # Zapisz metadata
        self.index_manager._save_file_hashes()
        
        # Chroma w nowej wersji automatycznie zapisuje zmiany
        # więc nie trzeba wywołać persist()
        logger.info("Indeks zapisany automatycznie")
        
        logger.info("=== PODSUMOWANIE INDEKSOWANIA ===")
        logger.info(f"Pliki przetwarzane: {stats['processed_files']}/{stats['total_files']}")
        logger.info(f"Łączna liczba chunków: {stats['total_chunks']}")
        logger.info(f"Błędy: {stats['errors']}")
        
        return stats


def main():
    """Główna funkcja uruchamiająca proces indeksowania."""
    try:
        # Waliduj konfigurację
        validate_config()
        
        # Utwórz ingestor i uruchom indeksowanie
        ingestor = DocumentIngestor()
        stats = ingestor.ingest_all()
        
        if stats['processed_files'] == 0 and stats['total_files'] > 0:
            logger.warning("Żadne pliki nie zostały przetworzone. Sprawdź logi powyżej.")
            return 1
        elif stats['total_files'] == 0:
            logger.warning(f"Brak obsługiwanych plików w folderze {config.DATA_DIR}")
            logger.info("Obsługiwane formaty: .md, .pdf, .txt, .docx")
            return 1
        else:
            logger.info("✓ Indeksowanie zakończone pomyślnie!")
            return 0
            
    except Exception as e:
        logger.error(f"Błąd krytyczny: {str(e)}")
        return 1


if __name__ == "__main__":
    exit(main())
