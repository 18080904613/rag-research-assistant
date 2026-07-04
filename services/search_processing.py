"""
论文检索后台任务
封装论文搜索的完整处理流程
"""
from datetime import datetime
from services.rag_config import RAG_SUB_DIRECTIONS
from services.paper_search_service import search_papers, sort_papers


def process_paper_search(
    keyword: str,
    selected_sub_directions: list,
    selected_sources: list,
    filter_venue: str,
    filter_academic_level: str,
    filter_year_from: int,
    filter_year_to: int,
    filter_author: str,
    filter_source_type: str,
    rag_only: bool,
    high_level_only: bool,
    search_sort: str,
    task_id: str = None
) -> dict:
    """
    后台执行论文搜索
    
    Args:
        keyword: 搜索关键词
        selected_sub_directions: RAG子方向列表
        selected_sources: 数据源列表
        filter_venue: 会议/期刊筛选
        filter_academic_level: 学术等级筛选
        filter_year_from: 起始年份
        filter_year_to: 结束年份
        filter_author: 作者筛选
        filter_source_type: 来源类型筛选
        rag_only: 是否仅RAG论文
        high_level_only: 是否仅高水平论文
        search_sort: 排序方式
        task_id: 任务ID（用于更新进度）
    
    Returns:
        处理结果字典
    """
    result = {
        "status": "success",
        "results": [],
        "search_info": {},
        "error": ""
    }

    try:
        keywords = [keyword]
        if selected_sub_directions:
            for d in selected_sub_directions:
                if d in RAG_SUB_DIRECTIONS:
                    keywords.extend(RAG_SUB_DIRECTIONS[d]["keywords"][:2])

        papers = search_papers(
            keywords=keywords,
            rag_sub_directions=selected_sub_directions if selected_sub_directions else None,
            sources=selected_sources,
            venue_filter=filter_venue if filter_venue else None,
            academic_level=filter_academic_level if filter_academic_level != "all" else None,
            year_from=filter_year_from if filter_year_from != 2020 else None,
            year_to=filter_year_to if filter_year_to != datetime.now().year else None,
            author=filter_author if filter_author else None,
            source_type=filter_source_type if filter_source_type != "all" else None,
            rag_only=rag_only,
            high_level_only=high_level_only,
            max_results=200,
        )

        papers = sort_papers(papers, search_sort)

        result["results"] = papers
        result["search_info"] = {
            "keyword": keyword,
            "source_count": len(selected_sources),
            "time": datetime.now().strftime("%H:%M:%S"),
            "total": len(papers),
        }

    except Exception as e:
        result["status"] = "failed"
        result["error"] = str(e)
        result["search_info"] = {"error": str(e)}

    return result