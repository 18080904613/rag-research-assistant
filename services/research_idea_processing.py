"""
科研思路生成后台任务
封装科研思路与实验设计的完整处理流程
"""
from workflows.research_idea import research_idea_workflow


def process_research_idea(user_query: str, selected_paper_ids: list, task_id: str = None) -> dict:
    """
    后台执行科研思路生成
    
    Args:
        user_query: 用户研究方向
        selected_paper_ids: 选中的论文ID列表
        task_id: 任务ID（用于更新进度）
    
    Returns:
        处理结果字典
    """
    result = {
        "status": "success",
        "results": None,
        "summary": "",
        "idea_count": 0,
        "has_experiment": False,
        "confidence": "N/A",
        "error": ""
    }

    try:
        initial_state = {
            "task_id": task_id,
            "task_type": "research_idea",
            "user_query": user_query,
            "selected_paper_ids": selected_paper_ids,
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

        workflow_result = research_idea_workflow.invoke(initial_state)

        result["results"] = workflow_result

        idea_count = len(workflow_result.get("research_ideas", []))
        has_experiment = bool(workflow_result.get("experiment_plan"))
        vr = workflow_result.get("verification_result", {})
        confidence = vr.get("confidence_level", "N/A")

        summary_parts = [f"## 科研思路生成完成\n"]
        summary_parts.append(f"共生成 **{idea_count}** 个候选创新点，可信度: **{confidence}**\n")
        if has_experiment:
            summary_parts.append(f"已生成实验方案，包含研究设计、数据集、Baseline和评估指标\n")
        if workflow_result.get("agent_logs"):
            total_time = sum(log.get("duration", 0) for log in workflow_result["agent_logs"])
            summary_parts.append(f"\n---\n**执行耗时**: {total_time:.1f}秒，共调用 {len(workflow_result['agent_logs'])} 个Agent")

        result["summary"] = "".join(summary_parts)
        result["idea_count"] = idea_count
        result["has_experiment"] = has_experiment
        result["confidence"] = confidence

    except Exception as e:
        result["status"] = "failed"
        result["summary"] = f"抱歉，生成过程中出现错误: {str(e)}"
        result["error"] = str(e)

    return result