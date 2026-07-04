import logging
from typing import List, Dict, Tuple
from services.config import config

logger = logging.getLogger(__name__)

class TextSplitter:
    def __init__(self, chunk_size: int = None, chunk_overlap: int = None):
        self.chunk_size = chunk_size or config.CHUNK_SIZE
        self.chunk_overlap = chunk_overlap or config.CHUNK_OVERLAP
    
    def split_text(self, text: str) -> List[str]:
        chunks = []
        text = text.strip()
        
        if not text:
            return chunks
        
        sentences = self._split_into_sentences(text)
        current_chunk = []
        current_length = 0
        
        for sentence in sentences:
            sentence_length = len(sentence)
            space_length = 1 if current_chunk else 0
            
            if current_length + space_length + sentence_length <= self.chunk_size:
                current_chunk.append(sentence)
                current_length += space_length + sentence_length
            else:
                if current_chunk:
                    chunks.append(" ".join(current_chunk))
                
                overlap = self._get_overlap(current_chunk)
                overlap_length = sum(len(s) for s in overlap) + (len(overlap) - 1 if overlap else 0)
                
                if overlap_length + 1 + sentence_length <= self.chunk_size:
                    current_chunk = overlap + [sentence]
                    current_length = overlap_length + 1 + sentence_length
                else:
                    current_chunk = [sentence]
                    current_length = sentence_length
        
        if current_chunk:
            chunks.append(" ".join(current_chunk))
        
        return chunks
    
    def split_pages(self, pages: List[Dict]) -> List[Dict]:
        all_chunks = []
        
        for page in pages:
            page_text = page["text"]
            page_chunks = self.split_text(page_text)
            
            for i, chunk in enumerate(page_chunks):
                all_chunks.append({
                    "page_number": page["page_number"],
                    "chunk_index": i,
                    "chunk_id": f"page_{page['page_number']}_chunk_{i}",
                    "text": chunk,
                    "word_count": len(chunk.split())
                })
        
        return all_chunks
    
    def _split_into_sentences(self, text: str) -> List[str]:
        import re
        sentences = re.split(r'(?<=[.!?])\s+', text)
        return [s.strip() for s in sentences if s.strip()]
    
    def _get_overlap(self, chunks: List[str]) -> List[str]:
        if not chunks:
            return []
        
        overlap_length = 0
        overlap_chunks = []
        
        for chunk in reversed(chunks):
            if overlap_length + len(chunk) <= self.chunk_overlap:
                overlap_chunks.insert(0, chunk)
                overlap_length += len(chunk)
            else:
                break
        
        return overlap_chunks

text_splitter = TextSplitter()