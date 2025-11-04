"""
Vector database for FAQ and document retrieval using ChromaDB.
"""
import chromadb
from chromadb.config import Settings as ChromaSettings
from langchain_community.vectorstores import Chroma
from langchain_community.embeddings import HuggingFaceEmbeddings
from typing import List, Dict
from config.settings import settings
import os


class VectorStore:
    """Manages vector database for FAQ and document retrieval."""

    def __init__(self):
        """Initialize vector store with ChromaDB and embeddings."""
        self.embedding_model = HuggingFaceEmbeddings(
            model_name=settings.embedding_model,
            model_kwargs={'device': 'cpu'},
            encode_kwargs={'normalize_embeddings': True}
        )

        # Create directory if it doesn't exist
        os.makedirs(settings.vector_db_path, exist_ok=True)

        # Initialize ChromaDB
        self.vectorstore = Chroma(
            collection_name="helpdesk_faqs",
            embedding_function=self.embedding_model,
            persist_directory=settings.vector_db_path
        )

    def add_documents(self, documents: List[Dict[str, str]]):
        """
        Add documents to the vector store.

        Args:
            documents: List of dicts with 'text' and 'metadata' keys
        """
        texts = [doc['text'] for doc in documents]
        metadatas = [doc.get('metadata', {}) for doc in documents]

        self.vectorstore.add_texts(
            texts=texts,
            metadatas=metadatas
        )
        self.vectorstore.persist()

    def search(self, query: str, k: int = 3) -> List[Dict]:
        """
        Search for relevant documents.

        Args:
            query: Search query
            k: Number of results to return

        Returns:
            List of relevant documents with metadata
        """
        results = self.vectorstore.similarity_search_with_score(query, k=k)
        return [
            {
                'content': doc.page_content,
                'metadata': doc.metadata,
                'score': score
            }
            for doc, score in results
        ]

    def load_faqs_from_file(self, file_path: str):
        """
        Load FAQs from a JSON or text file.

        Args:
            file_path: Path to the FAQ file
        """
        import json

        if file_path.endswith('.json'):
            with open(file_path, 'r') as f:
                faqs = json.load(f)
                documents = [
                    {
                        'text': f"Q: {faq['question']}\nA: {faq['answer']}",
                        'metadata': {'type': 'faq', 'category': faq.get('category', 'general')}
                    }
                    for faq in faqs
                ]
                self.add_documents(documents)
        else:
            # Handle plain text format
            with open(file_path, 'r') as f:
                content = f.read()
                documents = [
                    {
                        'text': content,
                        'metadata': {'type': 'document', 'source': file_path}
                    }
                ]
                self.add_documents(documents)


# Singleton instance
_vector_store = None


def get_vector_store() -> VectorStore:
    """Get or create vector store singleton."""
    global _vector_store
    if _vector_store is None:
        _vector_store = VectorStore()
    return _vector_store
