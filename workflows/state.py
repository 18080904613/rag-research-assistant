from typing import TypedDict, Optional, List, Dict, Any

class ResearchState(TypedDict):
    task_id: str
    task_type: str
    user_query: str
    selected_paper_ids: List[int]
    retrieved_documents: List[Dict]
    paper_summaries: Dict[int, Dict]
    comparison_result: Dict
    research_ideas: List[Dict]
    experiment_plan: Dict
    verification_result: Dict
    agent_logs: List[Dict]
    errors: List[str]
    final_answer: str
    workflow_task_id: Optional[int]