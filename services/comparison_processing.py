"""
论文对比后台任务
封装多论文对比的完整处理流程
"""
from database.session import SessionLocal
from database.crud import get_paper_summary
from agents import comparison_agent, paper_reader_agent


def process_paper_comparison(paper_ids: list, papers_data: list, task_id: str = None) -> dict:
    """
    后台执行论文对比分析
    
    Args:
        paper_ids: 论文ID列表
        papers_data: 论文基础数据列表（包含title, authors, abstract等）
        task_id: 任务ID（用于更新进度）
    
    Returns:
        处理结果字典
    """
    result = {
        "status": "success",
        "comparison": None,
        "summaries": [],
        "error": ""
    }

    db = SessionLocal()
    try:
        summaries = []
        
        for paper_id in paper_ids:
            paper_obj = next((p for p in papers_data if p["id"] == paper_id), None)
            if not paper_obj:
                continue
            
            summary = get_paper_summary(db, paper_id)
            if summary and summary.summary_data:
                summaries.append({
                    "paper_id": paper_id,
                    "title": paper_obj["title"],
                    "authors": paper_obj["authors"] or "",
                    "abstract": paper_obj["abstract"] or "",
                    "summary": summary.summary_data
                })
            else:
                paper_result = paper_reader_agent.execute(paper_id=paper_id)
                if paper_result["status"] == "success":
                    summaries.append({
                        "paper_id": paper_id,
                        "title": paper_obj["title"],
                        "authors": paper_obj["authors"] or "",
                        "abstract": paper_obj["abstract"] or "",
                        "summary": paper_result["summary"]
                    })

        if len(summaries) >= 2:
            compare_result = comparison_agent.execute(paper_summaries=summaries)
            
            if compare_result["status"] == "success":
                result["comparison"] = compare_result["comparison"]
                result["summaries"] = summaries
            else:
                result["status"] = "failed"
                result["error"] = compare_result.get('error', '对比分析失败')
        else:
            result["status"] = "failed"
            result["error"] = "至少需要两篇论文的总结才能进行对比（部分论文总结生成失败）"

    except Exception as e:
        result["status"] = "failed"
        result["error"] = str(e)
    finally:
        db.close()

    return result