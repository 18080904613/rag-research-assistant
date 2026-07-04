from langgraph.graph import StateGraph, END
from workflows.state import ResearchState
from agents import coordinator_agent, knowledge_qa_agent, verification_agent
from database.session import SessionLocal
from database.crud import create_workflow_task, update_workflow_task, create_agent_log
import time
import logging
from datetime import datetime

logger = logging.getLogger(__name__)

def start_task_node(state: ResearchState) -> ResearchState:
    db = SessionLocal()
    task = create_workflow_task(db, "paper_qa", {
        "user_query": state["user_query"],
        "paper_ids": state["selected_paper_ids"]
    })
    db.close()
    state["workflow_task_id"] = task.id
    return state

def coordinator_node(state: ResearchState) -> ResearchState:
    start_time = time.time()
    logger.info("执行 CoordinatorAgent")
    
    result = coordinator_agent.execute(state["user_query"])
    
    duration = time.time() - start_time
    
    db = SessionLocal()
    create_agent_log(
        db,
        task_id=state["task_id"],
        workflow_task_id=state["workflow_task_id"],
        agent_name="CoordinatorAgent",
        call_order=1,
        input_summary=state["user_query"],
        output_summary=f"任务类型: {result['task_type']}",
        status="success",
        duration=duration
    )
    db.close()
    
    state["task_type"] = result["task_type"]
    
    state["agent_logs"].append({
        "agent_name": "CoordinatorAgent",
        "status": "success",
        "output_summary": f"任务类型: {result['task_type']}",
        "duration": duration
    })
    
    return state

def qa_node(state: ResearchState) -> ResearchState:
    start_time = time.time()
    logger.info("执行 KnowledgeQAAgent")
    
    paper_ids = state["selected_paper_ids"] if state["selected_paper_ids"] else None
    top_k = state.get("top_k", config.TOP_K_RETRIEVAL)
    result = knowledge_qa_agent.execute(state["user_query"], paper_ids=paper_ids, top_k=top_k)
    
    duration = time.time() - start_time
    
    db = SessionLocal()
    create_agent_log(
        db,
        task_id=state["task_id"],
        workflow_task_id=state["workflow_task_id"],
        agent_name="KnowledgeQAAgent",
        call_order=2,
        input_summary=state["user_query"],
        output_summary=f"生成回答，引用{len(result.get('references', []))}条证据",
        status=result["status"],
        duration=duration
    )
    db.close()
    
    state["final_answer"] = result["answer"]
    state["retrieved_documents"] = result.get("references", [])
    
    state["agent_logs"].append({
        "agent_name": "KnowledgeQAAgent",
        "status": result["status"],
        "output_summary": f"生成回答，引用{len(result.get('references', []))}条证据",
        "duration": duration
    })
    
    return state

def verification_node(state: ResearchState) -> ResearchState:
    start_time = time.time()
    logger.info("执行 VerificationAgent")
    
    content = {
        "answer": state["final_answer"],
        "references": state["retrieved_documents"]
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
        input_summary="验证问答结果",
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
        "output_data": {
            "final_answer": state["final_answer"],
            "references": state["retrieved_documents"]
        },
        "completed_at": datetime.now()
    })
    db.close()
    
    state["agent_logs"].append({
        "agent_name": "Workflow",
        "status": "success",
        "output_summary": "论文问答任务完成"
    })
    
    return state

def build_paper_qa_workflow():
    workflow = StateGraph(ResearchState)
    
    workflow.add_node("start_task", start_task_node)
    workflow.add_node("coordinator", coordinator_node)
    workflow.add_node("qa", qa_node)
    workflow.add_node("verification", verification_node)
    workflow.add_node("complete_task", complete_task_node)
    
    workflow.add_edge("start_task", "coordinator")
    workflow.add_edge("coordinator", "qa")
    workflow.add_edge("qa", "verification")
    workflow.add_edge("verification", "complete_task")
    workflow.add_edge("complete_task", END)
    
    workflow.set_entry_point("start_task")
    
    return workflow.compile()

paper_qa_workflow = build_paper_qa_workflow()