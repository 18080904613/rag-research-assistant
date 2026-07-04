import chromadb
import uuid
import logging
from typing import List, Dict, Optional, Tuple
from services.config import config
from services.ollama_service import ollama_service

logger = logging.getLogger(__name__)

class VectorStore:
    def __init__(self):
        self.client = chromadb.PersistentClient(path=config.CHROMA_PERSIST_DIRECTORY)
        self.collection = self.client.get_or_create_collection(name="papers")
    
    def add_documents(self, documents: List[Dict]) -> bool:
        try:
            ids = []
            texts = []
            metadatas = []
            embeddings = []
            
            for doc in documents:
                doc_id = doc.get("chunk_id", str(uuid.uuid4()))
                text = doc.get("text", "")
                
                if not text:
                    continue
                
                embedding = ollama_service.embed(text)
                if not embedding:
                    continue
                
                ids.append(doc_id)
                texts.append(text)
                embeddings.append(embedding)
                
                metadatas.append({
                    "paper_id": doc.get("paper_id", ""),
                    "paper_title": doc.get("paper_title", ""),
                    "file_name": doc.get("file_name", ""),
                    "file_path": doc.get("file_path", ""),
                    "page_number": doc.get("page_number", 0),
                    "section_name": doc.get("section_name", ""),
                    "chunk_id": doc_id
                })
            
            if ids:
                self.collection.add(
                    ids=ids,
                    documents=texts,
                    metadatas=metadatas,
                    embeddings=embeddings
                )
                logger.info(f"Added {len(ids)} documents to vector store")
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to add documents to vector store: {e}")
            return False
    
    def search(self, query: str, top_k: int = None, 
               paper_ids: Optional[List[str]] = None) -> List[Dict]:
        try:
            top_k = top_k or config.TOP_K_RETRIEVAL
            embedding = ollama_service.embed(query)
            
            if not embedding:
                return []
            
            where_clause = None
            if paper_ids:
                where_clause = {"paper_id": {"$in": [str(pid) for pid in paper_ids]}}
            
            results = self.collection.query(
                query_embeddings=[embedding],
                n_results=top_k,
                where=where_clause,
                include=["documents", "metadatas", "distances"]
            )
            
            return self._format_results(results)
        except Exception as e:
            logger.error(f"Failed to search vector store: {e}")
            return []
    
    def get_document_count(self) -> int:
        try:
            return self.collection.count()
        except Exception as e:
            logger.error(f"Failed to get document count: {e}")
            return 0
    
    def delete_by_paper_id(self, paper_id: str) -> bool:
        try:
            result = self.collection.get(where={"paper_id": str(paper_id)})
            if result["ids"]:
                self.collection.delete(ids=result["ids"])
                logger.info(f"Deleted {len(result['ids'])} documents for paper {paper_id}")
                return True
            return False
        except Exception as e:
            logger.error(f"Failed to delete documents: {e}")
            return False
    
    def _format_results(self, results: Dict) -> List[Dict]:
        formatted = []
        ids = results.get("ids", [])[0] if results.get("ids") else []
        documents = results.get("documents", [])[0] if results.get("documents") else []
        metadatas = results.get("metadatas", [])[0] if results.get("metadatas") else []
        distances = results.get("distances", [])[0] if results.get("distances") else []
        
        for i, doc_id in enumerate(ids):
            formatted.append({
                "id": doc_id,
                "text": documents[i] if i < len(documents) else "",
                "metadata": metadatas[i] if i < len(metadatas) else {},
                "distance": distances[i] if i < len(distances) else 0.0,
                "score": 1.0 - distances[i] if i < len(distances) else 0.0
            })
        
        return formatted

vector_store = VectorStore()