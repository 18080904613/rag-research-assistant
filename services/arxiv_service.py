import requests
import logging
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from bs4 import BeautifulSoup
from services.config import config

logger = logging.getLogger(__name__)

class ArxivService:
    BASE_URL = "http://export.arxiv.org/api/query"
    
    def __init__(self):
        self.timeout = config.ARXIV_TIMEOUT
        self.max_results = config.ARXIV_MAX_RESULTS
    
    def search_papers(self, keywords: List[str], 
                      days: Optional[int] = None,
                      start_date: Optional[str] = None,
                      end_date: Optional[str] = None,
                      sort_by: str = "submittedDate",
                      sort_order: str = "descending",
                      max_results: Optional[int] = None) -> List[Dict[str, Any]]:
        all_papers = []
        seen_arxiv_ids = set()
        
        max_results = max_results or self.max_results
        
        for keyword in keywords[:5]:
            try:
                params = {
                    "search_query": f"all:{keyword}",
                    "max_results": max_results // len(keywords[:5]) if len(keywords[:5]) > 0 else max_results,
                    "sortBy": sort_by,
                    "sortOrder": sort_order
                }
                
                if days:
                    end_date = datetime.now().strftime("%Y%m%d")
                    start_date = (datetime.now() - timedelta(days=days)).strftime("%Y%m%d")
                
                if start_date and end_date:
                    params["from_date"] = start_date
                    params["to_date"] = end_date
                
                response = requests.get(self.BASE_URL, params=params, timeout=self.timeout)
                
                if response.status_code == 200:
                    papers = self._parse_response(response.text)
                    for paper in papers:
                        arxiv_id = paper.get("arxiv_id", "")
                        if arxiv_id and arxiv_id not in seen_arxiv_ids:
                            seen_arxiv_ids.add(arxiv_id)
                            all_papers.append(paper)
                
                logger.info(f"关键词 '{keyword}' 搜索到 {len(papers)} 篇论文")
            except requests.exceptions.Timeout:
                logger.error(f"arXiv搜索超时: {keyword}")
            except Exception as e:
                logger.error(f"arXiv搜索失败: {keyword}, 错误: {e}")
        
        all_papers.sort(key=lambda x: x.get("submitted_date", ""), reverse=True)
        
        return all_papers[:max_results]
    
    def get_paper_by_id(self, arxiv_id: str) -> Optional[Dict[str, Any]]:
        try:
            params = {
                "search_query": f"id:{arxiv_id}",
                "max_results": 1
            }
            
            response = requests.get(self.BASE_URL, params=params, timeout=self.timeout)
            
            if response.status_code == 200:
                papers = self._parse_response(response.text)
                return papers[0] if papers else None
        except Exception as e:
            logger.error(f"获取论文失败: {arxiv_id}, 错误: {e}")
        
        return None
    
    def check_connection(self) -> bool:
        try:
            response = requests.get(self.BASE_URL, params={"search_query": "test", "max_results": 1}, timeout=self.timeout)
            return response.status_code == 200
        except Exception:
            return False
    
    def _parse_response(self, xml_content: str) -> List[Dict[str, Any]]:
        papers = []
        
        try:
            soup = BeautifulSoup(xml_content, "xml")
            entries = soup.find_all("entry")
            
            for entry in entries:
                id_text = entry.find("id").text if entry.find("id") else ""
                arxiv_id = self._extract_arxiv_id(id_text)
                
                paper = {
                    "arxiv_id": arxiv_id,
                    "title": entry.find("title").text.strip().replace("\n", " ") if entry.find("title") else "",
                    "authors": ", ".join([author.find("name").text for author in entry.find_all("author")]) if entry.find_all("author") else "",
                    "abstract": entry.find("summary").text.strip().replace("\n", " ") if entry.find("summary") else "",
                    "paper_url": id_text.strip() if id_text else "",
                    "pdf_url": self._find_pdf_link(entry),
                    "submitted_date": entry.find("published").text.strip() if entry.find("published") else "",
                    "updated_date": entry.find("updated").text.strip() if entry.find("updated") else "",
                    "categories": ", ".join([tag.get("term") for tag in entry.find_all("category")]) if entry.find_all("category") else "",
                    "comments": entry.find("comment").text.strip() if entry.find("comment") else "",
                    "journal_ref": entry.find("journal_ref").text.strip() if entry.find("journal_ref") else "",
                    "doi": entry.find("doi").text.strip() if entry.find("doi") else ""
                }
                
                papers.append(paper)
        except Exception as e:
            logger.error(f"解析arXiv响应失败: {e}")
        
        return papers
    
    def _extract_arxiv_id(self, url: str) -> str:
        url = url.strip()
        if not url:
            return ""
        
        parts = url.split("/")
        if len(parts) >= 2:
            last_part = parts[-1]
            if "/" in last_part:
                return last_part
            
            if len(parts) >= 3:
                second_last = parts[-2]
                if second_last.isdigit() or (len(second_last) <= 5 and second_last.count('.') == 1):
                    return second_last + "/" + last_part
            
            return last_part
        return ""
    
    def _find_pdf_link(self, entry) -> str:
        for link in entry.find_all("link"):
            if link.get("title") == "pdf":
                return link.get("href")
        
        id_text = entry.find("id").text if entry.find("id") else ""
        arxiv_id = self._extract_arxiv_id(id_text)
        if arxiv_id:
            return f"https://arxiv.org/pdf/{arxiv_id}.pdf"
        return ""

arxiv_service = ArxivService()