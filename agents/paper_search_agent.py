import logging
from typing import Dict, List, Any
from datetime import datetime
from database.session import SessionLocal
from database.crud import create_paper, get_all_papers
from services.arxiv_service import arxiv_service
from services.config import config

logger = logging.getLogger(__name__)

class PaperSearchAgent:
    def __init__(self):
        self.name = "PaperSearchAgent"
        self.default_keywords = config.DEFAULT_KEYWORDS
    
    def execute(self, keywords: List[str] = None, days: int = 30, 
                sort_by: str = "submittedDate", limit: int = 20) -> Dict[str, Any]:
        try:
            keywords = keywords or self.default_keywords
            
            logger.info(f"PaperSearchAgent开始搜索，关键词: {keywords[:3]}...")
            
            papers = arxiv_service.search_papers(
                keywords=keywords,
                days=days,
                sort_by=sort_by,
                max_results=limit
            )
            
            logger.info(f"arXiv搜索到 {len(papers)} 篇论文")
            
            saved_count = 0
            db = SessionLocal()
            try:
                for paper_data in papers:
                    try:
                        submitted_date = None
                        if paper_data.get("submitted_date"):
                            submitted_date = datetime.fromisoformat(paper_data["submitted_date"].replace("Z", "+00:00"))
                        
                        updated_date = None
                        if paper_data.get("updated_date"):
                            updated_date = datetime.fromisoformat(paper_data["updated_date"].replace("Z", "+00:00"))
                        
                        paper = create_paper(db, {
                            "arxiv_id": paper_data.get("arxiv_id"),
                            "title": paper_data.get("title", ""),
                            "authors": paper_data.get("authors", ""),
                            "abstract": paper_data.get("abstract", ""),
                            "paper_url": paper_data.get("paper_url"),
                            "pdf_url": paper_data.get("pdf_url"),
                            "categories": paper_data.get("categories"),
                            "comments": paper_data.get("comments"),
                            "journal_ref": paper_data.get("journal_ref"),
                            "doi": paper_data.get("doi"),
                            "submitted_date": submitted_date,
                            "updated_date": updated_date
                        })
                        if paper:
                            saved_count += 1
                    except Exception as e:
                        logger.warning(f"保存论文失败: {paper_data.get('title')}, 错误: {e}")
            finally:
                db.close()
            
            logger.info(f"PaperSearchAgent完成，保存了 {saved_count} 篇论文")
            
            return {
                "status": "success",
                "found_count": len(papers),
                "saved_count": saved_count,
                "papers": papers
            }
        except Exception as e:
            logger.error(f"PaperSearchAgent错误: {e}")
            return {
                "status": "failed",
                "found_count": 0,
                "saved_count": 0,
                "papers": [],
                "error": str(e)
            }

paper_search_agent = PaperSearchAgent()

def get_saved_papers(db):
    return get_all_papers(db)