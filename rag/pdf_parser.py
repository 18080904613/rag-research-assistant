import fitz
import os
import logging
from typing import List, Dict, Tuple

logger = logging.getLogger(__name__)

class PDFParser:
    def __init__(self):
        pass
    
    def extract_text_by_page(self, file_path: str) -> List[Dict]:
        try:
            doc = fitz.open(file_path)
            pages = []
            
            for page_num in range(len(doc)):
                page = doc[page_num]
                text = page.get_text("text")
                text = self._clean_text(text)
                
                if text.strip():
                    pages.append({
                        "page_number": page_num + 1,
                        "text": text,
                        "word_count": len(text.split())
                    })
            
            doc.close()
            return pages
        except Exception as e:
            logger.error(f"Failed to parse PDF: {file_path}, error: {e}")
            return []
    
    def extract_metadata(self, file_path: str) -> Dict:
        try:
            doc = fitz.open(file_path)
            metadata = doc.metadata
            doc.close()
            
            return {
                "title": metadata.get("title", ""),
                "author": metadata.get("author", ""),
                "subject": metadata.get("subject", ""),
                "keywords": metadata.get("keywords", ""),
                "creation_date": metadata.get("creationDate", ""),
                "mod_date": metadata.get("modDate", ""),
                "page_count": len(doc) if doc else 0
            }
        except Exception as e:
            logger.error(f"Failed to extract metadata: {file_path}, error: {e}")
            return {}
    
    def _clean_text(self, text: str) -> str:
        import re
        lines = text.split("\n")
        cleaned_lines = []
        
        for line in lines:
            line = re.sub(r'\s+', ' ', line).strip()
            if line:
                cleaned_lines.append(line)
        
        return "\n".join(cleaned_lines)
    
    def save_text(self, text: str, output_path: str) -> bool:
        try:
            with open(output_path, "w", encoding="utf-8") as f:
                f.write(text)
            return True
        except Exception as e:
            logger.error(f"Failed to save text: {output_path}, error: {e}")
            return False

pdf_parser = PDFParser()