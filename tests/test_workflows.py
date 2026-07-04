import pytest
import tempfile
import os

@pytest.fixture(autouse=True, scope="session")
def setup_test_database():
    import database.session as session_module
    import services.config as config_module
    
    original_db_path = config_module.config.SQLITE_DATABASE_PATH
    
    with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as f:
        temp_db_path = f.name
    
    config_module.config.SQLITE_DATABASE_PATH = temp_db_path
    
    session_module.engine.dispose()
    session_module.engine = session_module.create_engine(
        f"sqlite:///{temp_db_path}", 
        connect_args={"check_same_thread": False}
    )
    session_module.SessionLocal = session_module.sessionmaker(
        autocommit=False, autoflush=False, bind=session_module.engine
    )
    
    session_module.Base.metadata.create_all(bind=session_module.engine)
    
    yield
    
    config_module.config.SQLITE_DATABASE_PATH = original_db_path
    session_module.engine.dispose()
    session_module.engine = session_module.create_engine(
        f"sqlite:///{original_db_path}", 
        connect_args={"check_same_thread": False}
    )
    session_module.SessionLocal = session_module.sessionmaker(
        autocommit=False, autoflush=False, bind=session_module.engine
    )
    
    os.unlink(temp_db_path)

def test_daily_recommendation_workflow():
    from workflows.daily_recommendation import build_daily_recommendation_workflow
    workflow = build_daily_recommendation_workflow()
    
    initial_state = {
        "task_id": "test_daily_rec",
        "task_type": "recommend_papers",
        "user_query": "每日推荐",
        "selected_paper_ids": [],
        "retrieved_documents": [],
        "paper_summaries": {},
        "comparison_result": {},
        "research_ideas": [],
        "experiment_plan": {},
        "verification_result": {},
        "agent_logs": [],
        "errors": [],
        "final_answer": ""
    }
    
    result = workflow.invoke(initial_state)
    
    assert "agent_logs" in result
    assert len(result["agent_logs"]) > 0

def test_paper_reading_workflow():
    from workflows.paper_reading import build_paper_reading_workflow
    workflow = build_paper_reading_workflow()
    
    initial_state = {
        "task_id": "test_paper_reading",
        "task_type": "summarize_paper",
        "user_query": "",
        "selected_paper_ids": [],
        "retrieved_documents": [],
        "paper_summaries": {},
        "comparison_result": {},
        "research_ideas": [],
        "experiment_plan": {},
        "verification_result": {},
        "agent_logs": [],
        "errors": [],
        "final_answer": ""
    }
    
    result = workflow.invoke(initial_state)
    
    assert "agent_logs" in result

def test_paper_qa_workflow():
    from workflows.paper_qa import build_paper_qa_workflow
    workflow = build_paper_qa_workflow()
    
    initial_state = {
        "task_id": "test_paper_qa",
        "task_type": "paper_qa",
        "user_query": "What is RAG?",
        "selected_paper_ids": [],
        "retrieved_documents": [],
        "paper_summaries": {},
        "comparison_result": {},
        "research_ideas": [],
        "experiment_plan": {},
        "verification_result": {},
        "agent_logs": [],
        "errors": [],
        "final_answer": ""
    }
    
    result = workflow.invoke(initial_state)
    
    assert "agent_logs" in result
    assert "final_answer" in result