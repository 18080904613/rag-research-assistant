"""
知识库问答后台任务
封装论文知识库问答的完整处理流程
"""
import json
from workflows.paper_qa import paper_qa_workflow


def process_knowledge_qa(user_query: str, selected_paper_ids: list, top_k: int, task_id: str = None) -> dict:
    """
    后台执行知识库问答
    
    Args:
        user_query: 用户提问
        selected_paper_ids: 选中的论文ID列表
        top_k: Top-K检索数量
        task_id: 任务ID（用于更新进度）
    
    Returns:
        处理结果字典，包含回答、来源、可信度等
    """
    result = {
        "status": "success",
        "answer": "",
        "sources": [],
        "confidence": "中",
        "has_enough_evidence": True,
        "error": ""
    }

    try:
        initial_state = {
            "task_id": task_id,
            "task_type": "knowledge_qa",
            "user_query": user_query,
            "selected_paper_ids": selected_paper_ids,
            "top_k": top_k,
            "retrieved_documents": [],
            "paper_summaries": {},
            "comparison_result": {},
            "research_ideas": [],
            "experiment_plan": {},
            "verification_result": {},
            "agent_logs": [],
            "errors": [],
            "final_answer": "",
            "workflow_task_id": None
        }

        workflow_result = paper_qa_workflow.invoke(initial_state)
        answer = workflow_result.get("final_answer", "抱歉，无法回答这个问题")

        has_enough = "没有足够证据" not in answer and "无法回答" not in answer

        sources = []
        if workflow_result.get("retrieved_documents"):
            seen = set()
            for doc in workflow_result["retrieved_documents"]:
                if "metadata" in doc:
                    title = doc["metadata"].get("paper_title", "")
                    page = doc["metadata"].get("page_number", 0)
                    score = doc.get("score", 0)
                    text_snippet = doc.get("text", "")
                    file_name = doc["metadata"].get("file_name", "")
                    section = doc["metadata"].get("section_name", doc["metadata"].get("section", ""))
                else:
                    title = doc.get("paper_title", "")
                    page = doc.get("page_number", 0)
                    score = doc.get("score", 0)
                    text_snippet = doc.get("text_fragment", doc.get("text", ""))
                    file_name = doc.get("file_name", "")
                    section = doc.get("section_name", doc.get("section", ""))

                if title and title not in seen:
                    seen.add(title)
                    sources.append({
                        "paper_title": title,
                        "page_number": page,
                        "score": score,
                        "text_snippet": text_snippet[:300],
                        "file_name": file_name,
                        "section_name": section,
                        "verified": score >= 0.4
                    })

        confidence = workflow_result.get("verification_result", {}).get("confidence_level", "中") if workflow_result.get("verification_result") else "中"

        result["answer"] = answer
        result["sources"] = sources[:5]
        result["confidence"] = confidence
        result["has_enough_evidence"] = has_enough

    except Exception as e:
        result["status"] = "failed"
        result["answer"] = f"抱歉，问答过程出现错误: {str(e)}"
        result["error"] = str(e)

    return result