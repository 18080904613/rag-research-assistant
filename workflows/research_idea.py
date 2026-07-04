from langgraph.graph import StateGraph, END
from workflows.state import ResearchState
from agents import (
    paper_reader_agent,
    comparison_agent,
    research_idea_agent,
    experiment_agent,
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
    task = create_workflow_task(db, "research_idea", {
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

def comparison_node(state: ResearchState) -> ResearchState:
    start_time = time.time()
    logger.info("执行 ComparisonAgent")
    
    if not state["paper_summaries"]:
        state["agent_logs"].append({
            "agent_name": "ComparisonAgent",
            "status": "failed",
            "output_summary": "没有论文总结可比较"
        })
        return state
    
    summaries_list = list(state["paper_summaries"].values())
    result = comparison_agent.execute(summaries_list)
    
    duration = time.time() - start_time
    
    db = SessionLocal()
    create_agent_log(
        db,
        task_id=state["task_id"],
        workflow_task_id=state["workflow_task_id"],
        agent_name="ComparisonAgent",
        call_order=2,
        input_summary=f"比较{len(summaries_list)}篇论文",
        output_summary="生成论文对比结果",
        status=result["status"],
        duration=duration
    )
    db.close()
    
    state["comparison_result"] = result.get("comparison", {})
    
    state["agent_logs"].append({
        "agent_name": "ComparisonAgent",
        "status": result["status"],
        "output_summary": "生成论文对比结果",
        "duration": duration
    })
    
    return state

def research_idea_node(state: ResearchState) -> ResearchState:
    start_time = time.time()
    logger.info("执行 ResearchIdeaAgent")
    
    result = research_idea_agent.execute(
        paper_summaries=list(state["paper_summaries"].values()),
        user_query=state["user_query"]
    )
    
    duration = time.time() - start_time
    
    db = SessionLocal()
    create_agent_log(
        db,
        task_id=state["task_id"],
        workflow_task_id=state["workflow_task_id"],
        agent_name="ResearchIdeaAgent",
        call_order=3,
        input_summary=state["user_query"],
        output_summary=f"生成{len(result.get('ideas', []))}个研究方向",
        status=result["status"],
        duration=duration
    )
    db.close()
    
    state["research_ideas"] = result.get("ideas", [])
    
    state["agent_logs"].append({
        "agent_name": "ResearchIdeaAgent",
        "status": result["status"],
        "output_summary": f"生成{len(state['research_ideas'])}个研究方向",
        "duration": duration
    })
    
    return state

def experiment_node(state: ResearchState) -> ResearchState:
    start_time = time.time()
    logger.info("执行 ExperimentAgent")
    
    if not state["research_ideas"]:
        state["agent_logs"].append({
            "agent_name": "ExperimentAgent",
            "status": "failed",
            "output_summary": "没有研究方向可生成实验方案"
        })
        return state
    
    idea_info = state["research_ideas"][0] if state["research_ideas"] else {}
    result = experiment_agent.execute(idea_info)
    
    duration = time.time() - start_time
    
    db = SessionLocal()
    create_agent_log(
        db,
        task_id=state["task_id"],
        workflow_task_id=state["workflow_task_id"],
        agent_name="ExperimentAgent",
        call_order=4,
        input_summary=f"为研究方向生成实验方案",
        output_summary="生成实验方案",
        status=result["status"],
        duration=duration
    )
    db.close()
    
    state["experiment_plan"] = result.get("experiment_plan", {})
    
    state["agent_logs"].append({
        "agent_name": "ExperimentAgent",
        "status": result["status"],
        "output_summary": "生成实验方案",
        "duration": duration
    })
    
    return state

def verification_node(state: ResearchState) -> ResearchState:
    start_time = time.time()
    logger.info("执行 VerificationAgent")
    
    content = {
        "research_ideas": state["research_ideas"],
        "experiment_plan": state["experiment_plan"],
        "comparison_result": state["comparison_result"]
    }
    
    result = verification_agent.execute(content)
    
    duration = time.time() - start_time
    
    db = SessionLocal()
    create_agent_log(
        db,
        task_id=state["task_id"],
        workflow_task_id=state["workflow_task_id"],
        agent_name="VerificationAgent",
        call_order=5,
        input_summary="验证研究思路和实验方案",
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
    state["final_answer"] = json.dumps({
        "research_ideas": state["research_ideas"],
        "experiment_plan": state["experiment_plan"]
    }, ensure_ascii=False)
    
    db = SessionLocal()
    update_workflow_task(db, workflow_task_id=state["workflow_task_id"], updates={
        "status": "success",
        "output_data": {
            "research_ideas": state["research_ideas"],
            "experiment_plan": state["experiment_plan"]
        },
        "completed_at": datetime.now()
    })
    db.close()
    
    state["agent_logs"].append({
        "agent_name": "Workflow",
        "status": "success",
        "output_summary": "科研思路任务完成"
    })
    
    return state

def build_research_idea_workflow():
    workflow = StateGraph(ResearchState)
    
    workflow.add_node("start_task", start_task_node)
    workflow.add_node("paper_reader", paper_reader_node)
    workflow.add_node("comparison", comparison_node)
    workflow.add_node("research_idea", research_idea_node)
    workflow.add_node("experiment", experiment_node)
    workflow.add_node("verification", verification_node)
    workflow.add_node("complete_task", complete_task_node)
    
    workflow.add_edge("start_task", "paper_reader")
    workflow.add_edge("paper_reader", "comparison")
    workflow.add_edge("comparison", "research_idea")
    workflow.add_edge("research_idea", "experiment")
    workflow.add_edge("experiment", "verification")
    workflow.add_edge("verification", "complete_task")
    workflow.add_edge("complete_task", END)
    
    workflow.set_entry_point("start_task")
    
    return workflow.compile()

research_idea_workflow = build_research_idea_workflow()