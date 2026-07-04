from langgraph.graph import StateGraph, END
from workflows.state import ResearchState
from agents import paper_reader_agent, verification_agent
from database.session import SessionLocal
from database.crud import create_workflow_task, update_workflow_task, create_agent_log
import time
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

def start_task_node(state: ResearchState) -> ResearchState:
    db = SessionLocal()
    task = create_workflow_task(db, "paper_reading", {
        "user_query": state["user_query"],
        "paper_ids": state["selected_paper_ids"]
    })
    db.close()
    state["workflow_task_id"] = task.id
    return state

def paper_reader_node(state: ResearchState) -> ResearchState:
    start_time = time.time()
    logger.info("执行 PaperReaderAgent")
    
    summaries = {}
    for paper_id in state["selected_paper_ids"]:
        result = paper_reader_agent.execute(paper_id=paper_id)
        if result["status"] == "success":
            summaries[paper_id] = result["summary"]
    
    duration = time.time() - start_time
    
    db = SessionLocal()
    create_agent_log(
        db,
        task_id=state["task_id"],
        workflow_task_id=state["workflow_task_id"],
        agent_name="PaperReaderAgent",
        call_order=1,
        input_summary=f"阅读论文: {state['selected_paper_ids']}",
        output_summary=f"生成{len(summaries)}篇论文总结",
        status="success",
        duration=duration
    )
    db.close()
    
    state["paper_summaries"] = summaries
    
    state["agent_logs"].append({
        "agent_name": "PaperReaderAgent",
        "status": "success",
        "output_summary": f"生成{len(summaries)}篇论文总结",
        "duration": duration
    })
    
    return state

def verification_node(state: ResearchState) -> ResearchState:
    start_time = time.time()
    logger.info("执行 VerificationAgent")
    
    result = verification_agent.execute(state["paper_summaries"])
    
    duration = time.time() - start_time
    
    db = SessionLocal()
    create_agent_log(
        db,
        task_id=state["task_id"],
        workflow_task_id=state["workflow_task_id"],
        agent_name="VerificationAgent",
        call_order=2,
        input_summary="验证论文总结",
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
    import json
    state["final_answer"] = json.dumps(state["paper_summaries"], ensure_ascii=False)
    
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
        "output_summary": "论文阅读任务完成"
    })
    
    return state

def build_paper_reading_workflow():
    workflow = StateGraph(ResearchState)
    
    workflow.add_node("start_task", start_task_node)
    workflow.add_node("paper_reader", paper_reader_node)
    workflow.add_node("verification", verification_node)
    workflow.add_node("complete_task", complete_task_node)
    
    workflow.add_edge("start_task", "paper_reader")
    workflow.add_edge("paper_reader", "verification")
    workflow.add_edge("verification", "complete_task")
    workflow.add_edge("complete_task", END)
    
    workflow.set_entry_point("start_task")
    
    return workflow.compile()

paper_reading_workflow = build_paper_reading_workflow()