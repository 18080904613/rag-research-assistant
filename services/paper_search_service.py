"""
多来源论文检索服务
整合 arXiv、Semantic Scholar、Crossref、OpenAlex 等数据源
支持RAG领域过滤、去重、学术等级分类
"""
import requests
import logging
import time
import re
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple
from difflib import SequenceMatcher
from services.rag_config import (
    is_rag_related, classify_academic_level, is_high_level,
    RAG_SUB_DIRECTIONS
)

logger = logging.getLogger(__name__)

# ============================================================
# 数据源配置
# ============================================================
ARXIV_TIMEOUT = 30
SEMANTIC_SCHOLAR_TIMEOUT = 20
CROSSREF_TIMEOUT = 20
OPENALEX_TIMEOUT = 20

# 去重阈值
TITLE_SIMILARITY_THRESHOLD = 0.85


def _title_similarity(t1: str, t2: str) -> float:
    """计算两个标题的相似度"""
    return SequenceMatcher(None, t1.lower().strip(), t2.lower().strip()).ratio()


def _normalize_title(title: str) -> str:
    """标准化标题"""
    return re.sub(r'\s+', ' ', title.lower().strip().rstrip('.'))


def _extract_doi(text: str) -> Optional[str]:
    """从文本中提取DOI"""
    doi_pattern = r'10\.\d{4,9}/[-._;()/:A-Za-z0-9]+'
    match = re.search(doi_pattern, text)
    return match.group(0) if match else None


def _extract_year(date_str: str) -> Optional[int]:
    """从日期字符串提取年份"""
    if not date_str:
        return None
    match = re.search(r'(\d{4})', date_str)
    return int(match.group(1)) if match else None


# ============================================================
# arXiv 搜索
# ============================================================
def search_arxiv(keywords: List[str], max_results: int = 100,
                 start_date: str = None, end_date: str = None,
                 sort_by: str = "submittedDate") -> List[Dict[str, Any]]:
    """搜索arXiv"""
    from services.arxiv_service import arxiv_service

    all_papers = []
    seen_ids = set()

    for keyword in keywords[:5]:
        try:
            papers = arxiv_service.search_papers(
                [keyword],
                start_date=start_date,
                end_date=end_date,
                sort_by=sort_by,
                max_results=max_results // len(keywords[:5])
            )
            for p in papers:
                aid = p.get("arxiv_id", "")
                if aid and aid not in seen_ids:
                    seen_ids.add(aid)
                    p["source"] = "arXiv"
                    p["source_type"] = "preprint"
                    all_papers.append(p)
            time.sleep(0.5)  # 避免请求过快
        except Exception as e:
            logger.warning(f"arXiv搜索失败 [{keyword}]: {e}")

    return all_papers


# ============================================================
# Semantic Scholar 搜索
# ============================================================
def search_semantic_scholar(query: str, max_results: int = 50,
                            year_from: str = None, year_to: str = None,
                            venue_filter: List[str] = None) -> List[Dict[str, Any]]:
    """
    搜索 Semantic Scholar API
    https://api.semanticscholar.org/api-docs/graph
    """
    base_url = "https://api.semanticscholar.org/graph/v1/paper/search"
    papers = []

    try:
        params = {
            "query": query,
            "limit": min(max_results, 100),
            "fields": "title,authors,abstract,year,venue,publicationTypes,externalIds,"
                      "citationCount,influentialCitationCount,openAccessPdf,url,"
                      "publicationDate,journal,publicationVenue"
        }

        if year_from:
            params["year"] = f"{year_from}-"
        if year_to:
            # 更新year参数
            pass

        resp = requests.get(base_url, params=params, timeout=SEMANTIC_SCHOLAR_TIMEOUT)

        if resp.status_code == 200:
            data = resp.json()
            for item in data.get("data", []):
                external_ids = item.get("externalIds", {})
                venue_info = item.get("venue", {}) or item.get("publicationVenue", {}) or {}
                journal_info = item.get("journal", {}) or {}

                venue_name = venue_info.get("name", "") or journal_info.get("name", "")
                pub_types = item.get("publicationTypes", [])
                source_type = "unknown"
                if "JournalArticle" in pub_types:
                    source_type = "journal"
                elif "Conference" in pub_types:
                    source_type = "conference"
                elif "Review" in pub_types:
                    source_type = "journal"

                paper = {
                    "title": item.get("title", ""),
                    "authors": ", ".join(
                        [a.get("name", "") for a in item.get("authors", [])]
                    ),
                    "abstract": item.get("abstract", ""),
                    "year": item.get("year"),
                    "submitted_date": item.get("publicationDate", ""),
                    "source": "Semantic Scholar",
                    "source_type": source_type,
                    "venue": venue_name,
                    "journal": journal_info.get("name", ""),
                    "citation_count": item.get("citationCount", 0),
                    "doi": external_ids.get("DOI", ""),
                    "arxiv_id": external_ids.get("ArXiv", ""),
                    "paper_url": item.get("url", ""),
                    "pdf_url": item.get("openAccessPdf", {}).get("url", ""),
                    "categories": "",
                    "comments": "",
                    "journal_ref": venue_name,
                    "external_ids": external_ids,
                }
                papers.append(paper)
            time.sleep(1)
    except Exception as e:
        logger.warning(f"Semantic Scholar搜索失败: {e}")

    return papers


# ============================================================
# Crossref 搜索
# ============================================================
def search_crossref(query: str, max_results: int = 30,
                    year_from: str = None, year_to: str = None,
                    source_type: str = None) -> List[Dict[str, Any]]:
    """
    搜索 Crossref API
    https://api.crossref.org/
    """
    base_url = "https://api.crossref.org/works"
    papers = []

    try:
        params = {
            "query": query,
            "rows": min(max_results, 100),
            "sort": "relevance",
        }

        if source_type == "journal":
            params["filter"] = "type:journal-article"
        elif source_type == "conference":
            params["filter"] = "type:proceedings-article"

        if year_from:
            filter_str = params.get("filter", "")
            if filter_str:
                filter_str += f",from-pub-date:{year_from}-01-01"
            else:
                filter_str = f"from-pub-date:{year_from}-01-01"
            params["filter"] = filter_str

        if year_to:
            filter_str = params.get("filter", "")
            if filter_str:
                filter_str += f",until-pub-date:{year_to}-12-31"
            else:
                filter_str = f"until-pub-date:{year_to}-12-31"
            params["filter"] = filter_str

        resp = requests.get(base_url, params=params, timeout=CROSSREF_TIMEOUT)

        if resp.status_code == 200:
            data = resp.json()
            for item in data.get("message", {}).get("items", []):
                title_list = item.get("title", [])
                title = title_list[0] if title_list else ""

                authors = []
                for author in item.get("author", []):
                    given = author.get("given", "")
                    family = author.get("family", "")
                    authors.append(f"{given} {family}".strip())

                pub_type = item.get("type", "")
                if pub_type in ("journal-article", "journal"):
                    s_type = "journal"
                elif pub_type in ("proceedings-article", "proceedings"):
                    s_type = "conference"
                else:
                    s_type = "unknown"

                published_date = ""
                date_parts = item.get("published-print", {}).get("date-parts", [[]])[0]
                if date_parts:
                    published_date = "-".join(str(d) for d in date_parts)

                container = item.get("container-title", [])
                venue = container[0] if container else ""

                paper = {
                    "title": title,
                    "authors": ", ".join(authors),
                    "abstract": item.get("abstract", ""),
                    "year": date_parts[0] if date_parts else None,
                    "submitted_date": published_date,
                    "source": "Crossref",
                    "source_type": s_type,
                    "venue": venue,
                    "journal": venue,
                    "citation_count": item.get("is-referenced-by-count", 0),
                    "doi": item.get("DOI", ""),
                    "arxiv_id": "",
                    "paper_url": f"https://doi.org/{item.get('DOI', '')}" if item.get("DOI") else "",
                    "pdf_url": "",
                    "categories": "",
                    "comments": "",
                    "journal_ref": venue,
                    "external_ids": {"DOI": item.get("DOI", "")},
                }
                papers.append(paper)
            time.sleep(1)
    except Exception as e:
        logger.warning(f"Crossref搜索失败: {e}")

    return papers


# ============================================================
# OpenAlex 搜索
# ============================================================
def search_openalex(query: str, max_results: int = 50,
                    year_from: str = None, year_to: str = None,
                    source_type: str = None) -> List[Dict[str, Any]]:
    """
    搜索 OpenAlex API
    https://docs.openalex.org/
    """
    base_url = "https://api.openalex.org/works"
    papers = []

    try:
        params = {
            "search": query,
            "per_page": min(max_results, 200),
            "sort": "cited_by_count:desc",
        }

        if source_type == "journal":
            params["filter"] = "type:journal-article"
        elif source_type == "conference":
            params["filter"] = "type:proceedings"

        resp = requests.get(base_url, params=params, timeout=OPENALEX_TIMEOUT)

        if resp.status_code == 200:
            data = resp.json()
            for item in data.get("results", []):
                title = item.get("title", "")

                authors_list = []
                for authorship in item.get("authorships", []):
                    author = authorship.get("author", {})
                    authors_list.append(author.get("display_name", ""))

                pub_type = item.get("type", "")
                if pub_type == "journal-article":
                    s_type = "journal"
                elif pub_type == "proceedings":
                    s_type = "conference"
                elif pub_type == "posted-content":
                    s_type = "preprint"
                else:
                    s_type = "unknown"

                venue = ""
                if item.get("primary_location") and item["primary_location"].get("source"):
                    venue = item["primary_location"]["source"].get("display_name", "")

                published_date = item.get("publication_date", "")
                year = int(published_date[:4]) if published_date else None

                # 提取 arXiv ID
                arxiv_id = ""
                if item.get("primary_location") and item["primary_location"].get("source"):
                    host = item["primary_location"]["source"].get("host_organization_name", "")
                    if "arxiv" in host.lower():
                        landing_url = item["primary_location"].get("landing_page_url", "")
                        arxiv_match = re.search(r'(\d{4}\.\d{4,5}v?\d*)', landing_url)
                        if arxiv_match:
                            arxiv_id = arxiv_match.group(1)

                paper = {
                    "title": title,
                    "authors": ", ".join(authors_list),
                    "abstract": item.get("abstract", ""),
                    "year": year,
                    "submitted_date": published_date,
                    "source": "OpenAlex",
                    "source_type": s_type,
                    "venue": venue,
                    "journal": venue,
                    "citation_count": item.get("cited_by_count", 0),
                    "doi": item.get("doi", ""),
                    "arxiv_id": arxiv_id,
                    "paper_url": item.get("doi", ""),
                    "pdf_url": "",
                    "categories": "",
                    "comments": "",
                    "journal_ref": venue,
                    "external_ids": {},
                }
                papers.append(paper)
            time.sleep(1)
    except Exception as e:
        logger.warning(f"OpenAlex搜索失败: {e}")

    return papers


# ============================================================
# 论文增强 - 通过Semantic Scholar补充引用等元数据
# ============================================================
def enrich_paper_metadata(paper: Dict[str, Any]) -> Dict[str, Any]:
    """通过外部API补充论文元数据"""
    # 尝试通过 DOI 或 arXiv ID 获取更多信息
    doi = paper.get("doi", "")
    arxiv_id = paper.get("arxiv_id", "")

    if not paper.get("citation_count") and (doi or arxiv_id):
        try:
            identifier = f"DOI:{doi}" if doi else f"ArXiv:{arxiv_id}"
            url = f"https://api.semanticscholar.org/graph/v1/paper/{identifier}"
            params = {"fields": "citationCount,venue,publicationTypes,journal,year"}
            resp = requests.get(url, params=params, timeout=10)
            if resp.status_code == 200:
                data = resp.json()
                if data.get("citationCount"):
                    paper["citation_count"] = data["citationCount"]
                if not paper.get("venue") and data.get("venue"):
                    paper["venue"] = data["venue"].get("name", "") or data.get("journal", {}).get("name", "")
                if data.get("year"):
                    paper["year"] = data["year"]
            time.sleep(0.5)
        except Exception:
            pass

    return paper


# ============================================================
# 去重逻辑
# ============================================================
def deduplicate_papers(papers: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    多来源论文去重
    基于：arXiv ID > DOI > 标题相似度
    """
    if not papers:
        return []

    # 第一轮：按 arXiv ID 去重
    arxiv_map = {}
    non_arxiv = []
    for p in papers:
        aid = p.get("arxiv_id", "").strip()
        if aid:
            if aid not in arxiv_map:
                arxiv_map[aid] = p
            else:
                # 合并元数据，保留更丰富的信息
                existing = arxiv_map[aid]
                _merge_paper(existing, p)
        else:
            non_arxiv.append(p)

    deduped = list(arxiv_map.values())

    # 第二轮：按 DOI 去重
    doi_map = {}
    for p in deduped + non_arxiv:
        doi = p.get("doi", "").strip().lower()
        if doi:
            if doi not in doi_map:
                doi_map[doi] = p
            else:
                _merge_paper(doi_map[doi], p)

    # 按 DOI 去重后的结果
    result_set = {}
    for p in doi_map.values():
        aid = p.get("arxiv_id", "").strip()
        key = aid if aid else p.get("doi", "")
        result_set[key] = p

    # 第三轮：按标题相似度去重
    final = []
    for p in result_set.values():
        dup = False
        for existing in final:
            if _title_similarity(p.get("title", ""), existing.get("title", "")) >= TITLE_SIMILARITY_THRESHOLD:
                _merge_paper(existing, p)
                dup = True
                break
        if not dup:
            final.append(p)

    return final


def _merge_paper(target: Dict, source: Dict):
    """合并论文元数据，保留更丰富的信息"""
    # 优先保留 non-empty 的字段
    for field in ["abstract", "authors", "citation_count", "venue", "journal",
                  "doi", "categories", "comments", "year", "submitted_date"]:
        if not target.get(field) and source.get(field):
            target[field] = source[field]

    # arXiv ID 优先保留
    if not target.get("arxiv_id") and source.get("arxiv_id"):
        target["arxiv_id"] = source["arxiv_id"]

    # PDF 链接优先保留
    if not target.get("pdf_url") and source.get("pdf_url"):
        target["pdf_url"] = source["pdf_url"]

    # 如果来源是正式发表的，优先级更高
    if source.get("source_type") in ("journal", "conference") and target.get("source_type") == "preprint":
        target["published_venue"] = target.get("venue", "")
        target["venue"] = source.get("venue", "")
        target["journal"] = source.get("journal", "")
        target["source_type"] = source.get("source_type", "")

    # 如果 target 有正式发表信息，保留 arXiv 链接
    if target.get("journal_ref") and source.get("source") == "arXiv":
        # 已经在 target 中，保留 arXiv 来源作为补充
        pass


# ============================================================
# 统一搜索入口
# ============================================================
def search_papers(
    keywords: List[str],
    rag_sub_directions: List[str] = None,
    sources: List[str] = None,
    venue_filter: str = None,
    academic_level: str = None,
    year_from: int = None,
    year_to: int = None,
    author: str = None,
    has_pdf: bool = None,
    has_code: bool = None,
    is_favorited: bool = None,
    in_knowledge_base: bool = None,
    source_type: str = None,
    max_results: int = 200,
    rag_only: bool = True,
    high_level_only: bool = False,
) -> List[Dict[str, Any]]:
    """
    统一论文检索入口

    Args:
        keywords: 搜索关键词列表
        rag_sub_directions: RAG子方向列表
        sources: 数据源列表 ["arXiv", "Semantic Scholar", "Crossref", "OpenAlex"]
        venue_filter: 会议/期刊名称筛选
        academic_level: 学术等级筛选
        year_from: 起始年份
        year_to: 结束年份
        author: 作者筛选
        has_pdf: 是否有PDF
        has_code: 是否有开源代码
        source_type: 论文来源类型 (journal/conference/preprint)
        max_results: 最大结果数
        rag_only: 仅显示RAG相关论文
        high_level_only: 仅显示高水平论文
    """
    if sources is None:
        sources = ["arXiv"]

    if keywords is None:
        keywords = ["retrieval augmented generation"]

    query = " ".join(keywords[:3])

    start_date = f"{year_from}-01-01" if year_from else None
    end_date = f"{year_to}-12-31" if year_to else None

    all_papers = []

    # 并行搜索各数据源
    for source in sources:
        try:
            if source == "arXiv":
                papers = search_arxiv(
                    keywords, max_results=max_results,
                    start_date=start_date, end_date=end_date
                )
            elif source == "Semantic Scholar":
                papers = search_semantic_scholar(
                    query, max_results=max_results,
                    year_from=str(year_from) if year_from else None,
                    year_to=str(year_to) if year_to else None,
                    venue_filter=[venue_filter] if venue_filter else None
                )
            elif source == "Crossref":
                papers = search_crossref(
                    query, max_results=max_results,
                    year_from=str(year_from) if year_from else None,
                    year_to=str(year_to) if year_to else None,
                    source_type=source_type
                )
            elif source == "OpenAlex":
                papers = search_openalex(
                    query, max_results=max_results,
                    year_from=str(year_from) if year_from else None,
                    year_to=str(year_to) if year_to else None,
                    source_type=source_type
                )
            else:
                continue

            all_papers.extend(papers)
            logger.info(f"数据源 [{source}] 返回 {len(papers)} 篇论文")
        except Exception as e:
            logger.error(f"数据源 [{source}] 搜索失败: {e}")

    # 去重
    all_papers = deduplicate_papers(all_papers)
    logger.info(f"去重后共 {len(all_papers)} 篇论文")

    # RAG 相关性过滤
    if rag_only:
        rag_papers = []
        for p in all_papers:
            is_rag, score, directions = is_rag_related(
                p.get("title", ""),
                p.get("abstract", ""),
                p.get("categories", "")
            )
            if is_rag:
                p["rag_score"] = score
                p["rag_directions"] = directions
                rag_papers.append(p)
        all_papers = rag_papers
        logger.info(f"RAG过滤后共 {len(all_papers)} 篇论文")

    # 为每篇论文添加学术等级
    for p in all_papers:
        venue = p.get("venue", "") or p.get("journal", "") or p.get("journal_ref", "")
        classification = classify_academic_level(venue, p.get("source_type", ""))
        p["academic_level"] = classification["level"]
        p["academic_label"] = classification["label"]
        p["venue_type"] = classification["venue_type"]

    # 过滤条件
    filtered = []
    for p in all_papers:
        # 来源类型筛选
        if source_type and source_type != "all":
            if p.get("source_type") != source_type:
                continue

        # 会议/期刊筛选
        if venue_filter:
            venue = (p.get("venue", "") or p.get("journal", "") or p.get("journal_ref", "")).lower()
            if venue_filter.lower() not in venue:
                continue

        # 学术等级筛选
        if academic_level and academic_level != "all":
            if p.get("academic_level") != academic_level:
                continue

        # 年份筛选
        if year_from and p.get("year"):
            try:
                if int(p["year"]) < year_from:
                    continue
            except (ValueError, TypeError):
                pass
        if year_to and p.get("year"):
            try:
                if int(p["year"]) > year_to:
                    continue
            except (ValueError, TypeError):
                pass

        # 作者筛选
        if author:
            if author.lower() not in (p.get("authors", "") or "").lower():
                continue

        # 高水平论文筛选
        if high_level_only:
            if not is_high_level(p.get("academic_level", "")):
                continue

        # RAG 子方向筛选
        if rag_sub_directions:
            matched = False
            for d in rag_sub_directions:
                if d in (p.get("rag_directions", []) or []):
                    matched = True
                    break
            if not matched:
                continue

        filtered.append(p)

    return filtered


# ============================================================
# 论文排序
# ============================================================
def sort_papers(papers: List[Dict[str, Any]], sort_by: str = "relevance") -> List[Dict[str, Any]]:
    """
    论文排序
    sort_by: relevance, date_desc, date_asc, citations, academic_level
    """
    if sort_by == "date_desc":
        return sorted(papers, key=lambda p: p.get("submitted_date", "") or p.get("year", 0) or 0, reverse=True)
    elif sort_by == "date_asc":
        return sorted(papers, key=lambda p: p.get("submitted_date", "") or p.get("year", 0) or 0)
    elif sort_by == "citations":
        return sorted(papers, key=lambda p: p.get("citation_count", 0) or 0, reverse=True)
    elif sort_by == "academic_level":
        level_order = {"top_journal": 0, "top_conference": 0, "ccf_a": 1, "ccf_b": 2, "ccf_c": 3,
                       "other_journal": 4, "other_conference": 4, "preprint": 5, "unknown": 6}
        return sorted(papers, key=lambda p: level_order.get(p.get("academic_level", ""), 6))
    elif sort_by == "relevance":
        return sorted(papers, key=lambda p: p.get("rag_score", 0), reverse=True)
    return papers