import pytest
from unittest.mock import patch, MagicMock
from rag.vector_store import VectorStore, vector_store

def test_chroma_service_add_and_search():
    with patch('chromadb.PersistentClient') as mock_client:
        mock_collection = MagicMock()
        mock_client.return_value.get_or_create_collection.return_value = mock_collection
        
        store = VectorStore()
        
        docs = [{
            "chunk_id": "test1",
            "text": "test document",
            "paper_id": "1",
            "paper_title": "Test Paper",
            "file_name": "test.pdf",
            "page_number": 1
        }]
        
        with patch.object(store, '_format_results', return_value=[{"text": "test", "score": 0.9}]) as mock_format:
            with patch('services.ollama_service.ollama_service.embed', return_value=[0.1]*768) as mock_embed:
                result = store.add_documents(docs)
                assert result == True
                
                search_result = store.search("test query")
                assert len(search_result) == 1

def test_chroma_service_get_stats():
    with patch('chromadb.PersistentClient') as mock_client:
        mock_collection = MagicMock()
        mock_collection.count.return_value = 100
        mock_client.return_value.get_or_create_collection.return_value = mock_collection
        
        store = VectorStore()
        count = store.get_document_count()
        assert count == 100

def test_chroma_service_delete():
    with patch('chromadb.PersistentClient') as mock_client:
        mock_collection = MagicMock()
        mock_collection.get.return_value = {"ids": ["chunk1", "chunk2"]}
        mock_client.return_value.get_or_create_collection.return_value = mock_collection
        
        store = VectorStore()
        result = store.delete_by_paper_id("1")
        assert result == True
        mock_collection.delete.assert_called_once_with(ids=["chunk1", "chunk2"])

def test_chroma_service_cleanup():
    with patch('chromadb.PersistentClient') as mock_client:
        mock_collection = MagicMock()
        mock_collection.get.return_value = {"ids": []}
        mock_client.return_value.get_or_create_collection.return_value = mock_collection
        
        store = VectorStore()
        result = store.delete_by_paper_id("nonexistent")
        assert result == False