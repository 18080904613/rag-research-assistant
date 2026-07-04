from langgraph.graph import StateGraph, END
from workflows.state import ResearchState
from agents import (
    paper_search_agent,
    recommendation_agent,
    verification_agent
)
from database.session import SessionLocal
from database.crud import create_workflow_task, update_workflow_task, create_agent_log
import time
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

def start_task_node(state: ResearchState) -> ResearchState:
    db = SessionLocal()
    task = create_workflow_task(db, "daily_recommendation", {"user_query": state["user_query"]})
    db.close()
    state["workflow_task_id"] = task.id
    return state

def paper_search_node(state: ResearchState) -> ResearchState:
    start_time = time.time()
    logger.info("执行 PaperSearchAgent")
    
    result = paper_search_agent.execute(days=7)
    
    duration = time.time() - start_time
    
    db = SessionLocal()
    create_agent_log(
        db,
        task_id=state["task_id"],
        workflow_task_id=state["workflow_task_id"],
        agent_name="PaperSearchAgent",
        call_order=1,
        input_summary="搜索最近7天的RAG论文",
        output_summary=f"找到{result['found_count']}篇，保存{result['saved_count']}篇",
        status=result["status"],
        duration=duration
    )
    db.close()
    
    state["agent_logs"].append({
        "agent_name": "PaperSearchAgent",
        "status": result["status"],
        "output_summary": f"找到{result['found_count']}篇论文",
        "duration": duration
    })
    
    if result["status"] == "success":
        state["retrieved_documents"] = result["papers"]
    
    return state

def recommendation_node(state: ResearchState) -> ResearchState:
    start_time = time.time()
    logger.info("执行 RecommendationAgent")
    
    result = recommendation_agent.execute(days=7)
    
    duration = time.time() - start_time
    
    db = SessionLocal()
    create_agent_log(
        db,
        task_id=state["task_id"],
        workflow_task_id=state["workflow_task_id"],
        agent_name="RecommendationAgent",
        call_order=2,
        input_summary="基于用户兴趣推荐论文",
        output_summary=f"生成{len(result['recommendations'])}条推荐",
        status=result["status"],
        duration=duration
    )
    db.close()
    
    state["agent_logs"].append({
        "agent_name": "RecommendationAgent",
        "status": result["status"],
        "output_summary": f"生成{len(result['recommendations'])}条推荐",
        "duration": duration
    })
    
    if result["status"] == "success":
        import json
        # Convert Paper objects to serializable dicts
        serializable_recs = []
        for rec in result["recommendations"]:
            rec_copy = {
                "paper_id": rec.get("paper_id"),
                "recommendation_data": rec.get("recommendation_data", {}),
                "score": rec.get("score", 0),
                "embedding_similarity": rec.get("embedding_similarity", 0),
                "keyword_score": rec.get("keyword_score", 0),
                "freshness_score": rec.get("freshness_score", 0)
            }
            serializable_recs.append(rec_copy)
        state["final_answer"] = json.dumps(serializable_recs, ensure_ascii=False)
    
    return state

def verification_node(state: ResearchState) -> ResearchState:
    start_time = time.time()
    logger.info("执行 VerificationAgent")
    
    content = {
        "recommendations": state["final_answer"]
    }
    
    result = verification_agent.execute(content)
    
    duration = time.time() - start_time
    
    db = SessionLocal()
    create_agent_log(
        db,
        task_id=state["task_id"],
        workflow_task_id=state["workflow_task_id"],
        agent_name="VerificationAgent",
        call_order=3,
        input_summary="验证推荐结果",
        output_summary=f"可信度: {result['verification_result'].get('confidence_level', 'N/A')}",
        status=result["status"],
        duration=duration,
        verification_result=result["verification_result"]
    )
    db.close()
    
    state["verification_result"] = result.get("verification_result", {})
    
    state["agent_logs"].append({
        "agent_name": "VerificationAgent",
        "status": result["status"],
        "output_summary": f"可信度: {state['verification_result'].get('confidence_level', 'N/A')}",
        "duration": duration
    })
    
    return state

def complete_task_node(state: ResearchState) -> ResearchState:
    db = SessionLocal()
    update_workflow_task(db, workflow_task_id=state["workflow_task_id"], updates={
        "status": "success",
        "output_data": {"final_answer": state["final_answer"]},
        "completed_at": datetime.now()
    })
    db.close()
    
    state["agent_logs"].append({
        "agent_name": "Workflow",
        "status": "success",
        "output_summary": "每日推荐任务完成"
    })
    
    return state

def build_daily_recommendation_workflow():
    workflow = StateGraph(ResearchState)
    
    workflow.add_node("start_task", start_task_node)
    workflow.add_node("paper_search", paper_search_node)
    workflow.add_node("recommendation", recommendation_node)
    workflow.add_node("verification", verification_node)
    workflow.add_node("complete_task", complete_task_node)
    
    workflow.add_edge("start_task", "paper_search")
    workflow.add_edge("paper_search", "recommendation")
    workflow.add_edge("recommendation", "verification")
    workflow.add_edge("verification", "complete_task")
    workflow.add_edge("complete_task", END)
    
    workflow.set_entry_point("start_task")
    
    return workflow.compile()

daily_recommendation_workflow = build_daily_recommendation_workflow()