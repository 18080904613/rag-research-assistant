import os
from dotenv import load_dotenv

load_dotenv()

class Config:
    OLLAMA_BASE_URL: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    OLLAMA_LLM_MODEL: str = os.getenv("OLLAMA_LLM_MODEL", "qwen2.5:7b")
    OLLAMA_EMBEDDING_MODEL: str = os.getenv("OLLAMA_EMBEDDING_MODEL", "nomic-embed-text")
    
    CHROMA_PERSIST_DIRECTORY: str = os.getenv("CHROMA_PERSIST_DIRECTORY", "./data/chroma_db")
    SQLITE_DATABASE_PATH: str = os.getenv("SQLITE_DATABASE_PATH", "./data/research_assistant.db")
    UPLOAD_DIRECTORY: str = os.getenv("UPLOAD_DIRECTORY", "./data/uploads")
    
    TOP_K_RETRIEVAL: int = int(os.getenv("TOP_K_RETRIEVAL", 5))
    CHUNK_SIZE: int = int(os.getenv("CHUNK_SIZE", 1000))
    CHUNK_OVERLAP: int = int(os.getenv("CHUNK_OVERLAP", 150))
    DAILY_RECOMMENDATION_COUNT: int = int(os.getenv("DAILY_RECOMMENDATION_COUNT", 5))
    
    OLLAMA_TIMEOUT: int = int(os.getenv("OLLAMA_TIMEOUT", 300))
    OLLAMA_TEMPERATURE: float = float(os.getenv("OLLAMA_TEMPERATURE", 0.7))
    OLLAMA_MAX_TOKENS: int = int(os.getenv("OLLAMA_MAX_TOKENS", 4096))
    
    ARXIV_MAX_RESULTS: int = int(os.getenv("ARXIV_MAX_RESULTS", 100))
    ARXIV_TIMEOUT: int = int(os.getenv("ARXIV_TIMEOUT", 30))
    
    DEFAULT_KEYWORDS = [
        "retrieval augmented generation",
        "multi-hop RAG",
        "graph RAG",
        "agentic RAG",
        "adaptive RAG",
        "multimodal RAG",
        "evidence selection",
        "retrieval diversity",
        "query rewriting",
        "reranking",
        "RAG evaluation",
        "hallucination mitigation",
        "knowledge graph RAG",
        "lightweight RAG"
    ]
    
    DEFAULT_INTERESTS = [
        {"name": "Multi-hop RAG", "weight": 1.0},
        {"name": "Evidence Selection", "weight": 0.8},
        {"name": "Retrieval Diversity", "weight": 0.7},
        {"name": "Graph RAG", "weight": 0.9},
        {"name": "Adaptive RAG", "weight": 0.8},
        {"name": "RAG Evaluation", "weight": 0.7}
    ]
    
    @staticmethod
    def ensure_directories():
        os.makedirs(Config.CHROMA_PERSIST_DIRECTORY, exist_ok=True)
        os.makedirs(Config.UPLOAD_DIRECTORY, exist_ok=True)
        os.makedirs(os.path.dirname(Config.SQLITE_DATABASE_PATH), exist_ok=True)

config = Config()