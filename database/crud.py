from sqlalchemy.orm import Session
from database.models import (
    Paper, PaperChunk, UserInterest, PaperSummary, Recommendation,
    RecommendationFeedback, QASession, QAHistory, ResearchIdea,
    ExperimentPlan, WorkflowTask, AgentExecutionLog, SystemSetting
)
from datetime import datetime
import uuid
import json

def create_paper(db: Session, paper_data: dict) -> Paper:
    existing = db.query(Paper).filter(
        (Paper.arxiv_id == paper_data.get("arxiv_id")) |
        (Paper.file_hash == paper_data.get("file_hash"))
    ).first()
    
    if existing:
        return existing
    
    paper = Paper(
        arxiv_id=paper_data.get("arxiv_id"),
        title=paper_data.get("title", ""),
        authors=paper_data.get("authors", ""),
        abstract=paper_data.get("abstract", ""),
        paper_url=paper_data.get("paper_url"),
        pdf_url=paper_data.get("pdf_url"),
        pdf_local_path=paper_data.get("pdf_local_path"),
        categories=paper_data.get("categories"),
        comments=paper_data.get("comments"),
        journal_ref=paper_data.get("journal_ref"),
        doi=paper_data.get("doi"),
        submitted_date=paper_data.get("submitted_date"),
        updated_date=paper_data.get("updated_date"),
        file_hash=paper_data.get("file_hash")
    )
    db.add(paper)
    db.commit()
    db.refresh(paper)
    return paper

def get_paper_by_id(db: Session, paper_id: int) -> Paper:
    return db.query(Paper).filter(Paper.id == paper_id).first()

def get_paper_by_arxiv_id(db: Session, arxiv_id: str) -> Paper:
    return db.query(Paper).filter(Paper.arxiv_id == arxiv_id).first()

def get_paper_by_file_hash(db: Session, file_hash: str) -> Paper:
    return db.query(Paper).filter(Paper.file_hash == file_hash).first()

def get_all_papers(db: Session):
    return db.query(Paper).all()

def get_papers(db: Session, limit: int = 10):
    return db.query(Paper).order_by(Paper.created_at.desc()).limit(limit).all()

def get_indexed_papers(db: Session):
    return db.query(Paper).filter(Paper.is_indexed == True).all()

def get_favorite_papers(db: Session):
    return db.query(Paper).filter(Paper.is_favorite == True).all()

def update_paper(db: Session, paper_id: int, updates: dict):
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if paper:
        for key, value in updates.items():
            setattr(paper, key, value)
        db.commit()
        db.refresh(paper)
    return paper

def delete_paper(db: Session, paper_id: int):
    paper = db.query(Paper).filter(Paper.id == paper_id).first()
    if paper:
        db.delete(paper)
        db.commit()
    return paper

def create_paper_chunk(db: Session, chunk_data: dict) -> PaperChunk:
    existing = db.query(PaperChunk).filter(PaperChunk.chunk_id == chunk_data["chunk_id"]).first()
    if existing:
        return existing
    
    chunk = PaperChunk(
        paper_id=chunk_data["paper_id"],
        chunk_id=chunk_data["chunk_id"],
        text=chunk_data["text"],
        page_number=chunk_data.get("page_number"),
        section_name=chunk_data.get("section_name"),
        chunk_index=chunk_data.get("chunk_index"),
        word_count=chunk_data.get("word_count")
    )
    db.add(chunk)
    db.commit()
    db.refresh(chunk)
    return chunk

def get_paper_chunks(db: Session, paper_id: int):
    return db.query(PaperChunk).filter(PaperChunk.paper_id == paper_id).all()

def delete_paper_chunks(db: Session, paper_id: int):
    db.query(PaperChunk).filter(PaperChunk.paper_id == paper_id).delete()
    db.commit()

def create_or_update_user_interest(db: Session, name: str, weight: float = 1.0, embedding=None):
    interest = db.query(UserInterest).filter(UserInterest.name == name).first()
    if interest:
        interest.weight = weight
        if embedding:
            interest.embedding = embedding
    else:
        interest = UserInterest(name=name, weight=weight, embedding=embedding)
        db.add(interest)
    db.commit()
    db.refresh(interest)
    return interest

def create_user_interest(db: Session, name: str, weight: int = 5):
    return create_or_update_user_interest(db, name, weight)

def get_user_interests(db: Session):
    return db.query(UserInterest).all()

def get_all_user_interests(db: Session):
    return db.query(UserInterest).all()

def update_user_interest(db: Session, interest_id: int, updates: dict):
    interest = db.query(UserInterest).filter(UserInterest.id == interest_id).first()
    if interest:
        for key, value in updates.items():
            setattr(interest, key, value)
        db.commit()
        db.refresh(interest)
    return interest

def delete_user_interest(db: Session, interest_id: int):
    interest = db.query(UserInterest).filter(UserInterest.id == interest_id).first()
    if interest:
        db.delete(interest)
        db.commit()

def delete_all_user_interests(db: Session):
    db.query(UserInterest).delete()
    db.commit()

def create_paper_summary(db: Session, paper_id: int, summary_data: dict, verification_result=None):
    existing = db.query(PaperSummary).filter(PaperSummary.paper_id == paper_id).first()
    if existing:
        existing.summary_data = summary_data
        if verification_result:
            existing.verification_result = verification_result
    else:
        summary = PaperSummary(
            paper_id=paper_id,
            summary_data=summary_data,
            verification_result=verification_result
        )
        db.add(summary)
    db.commit()
    db.refresh(existing) if existing else None
    return existing or summary

def get_paper_summary(db: Session, paper_id: int):
    return db.query(PaperSummary).filter(PaperSummary.paper_id == paper_id).first()

def create_recommendation(db: Session, paper_id: int, score: float, recommendation_data: dict = None,
                          embedding_similarity: float = 0, keyword_match_score: float = 0,
                          freshness_score: float = 0, verification_result=None, workflow_task_id=None):
    recommendation = Recommendation(
        paper_id=paper_id,
        workflow_task_id=workflow_task_id,
        recommendation_data=recommendation_data or {},
        score=score,
        embedding_similarity=embedding_similarity,
        keyword_match_score=keyword_match_score,
        freshness_score=freshness_score,
        verification_result=verification_result
    )
    db.add(recommendation)
    db.commit()
    db.refresh(recommendation)
    return recommendation

def get_recommendations(db: Session, limit: int = 5):
    return db.query(Recommendation).order_by(Recommendation.score.desc()).limit(limit).all()

def get_recommendations_today(db: Session):
    today = datetime.now().date()
    return db.query(Recommendation).filter(
        Recommendation.created_at >= today
    ).order_by(Recommendation.score.desc()).all()

def create_workflow_task(db: Session, task_type: str, input_data: dict = None) -> WorkflowTask:
    task_id = str(uuid.uuid4())[:8]
    input_json = json.dumps(input_data, ensure_ascii=False) if input_data else None
    task = WorkflowTask(
        task_id=task_id,
        task_type=task_type,
        input_data=input_json,
        status="pending"
    )
    db.add(task)
    db.commit()
    db.refresh(task)
    return task

def update_workflow_task(db: Session, task_id: str = None, updates: dict = None, workflow_task_id: int = None):
    if workflow_task_id:
        task = db.query(WorkflowTask).filter(WorkflowTask.id == workflow_task_id).first()
    else:
        task = db.query(WorkflowTask).filter(WorkflowTask.task_id == task_id).first()
    
    if task:
        for key, value in (updates or {}).items():
            setattr(task, key, value)
        db.commit()
        db.refresh(task)
    return task

def create_agent_log(db: Session, task_id: str, agent_name: str, call_order: int,
                     input_summary: str, output_summary: str, status: str,
                     duration: float = 0, error_message=None, verification_result=None,
                     started_at=None, completed_at=None, workflow_task_id=None):
    log = AgentExecutionLog(
        task_id=task_id,
        workflow_task_id=workflow_task_id,
        agent_name=agent_name,
        call_order=call_order,
        input_summary=input_summary,
        output_summary=output_summary,
        status=status,
        duration=duration,
        error_message=error_message,
        verification_result=verification_result,
        started_at=started_at,
        completed_at=completed_at
    )
    db.add(log)
    db.commit()
    db.refresh(log)
    return log

def get_agent_logs(db: Session, task_id: str = None):
    query = db.query(AgentExecutionLog)
    if task_id:
        query = query.filter(AgentExecutionLog.task_id == task_id)
    return query.order_by(AgentExecutionLog.created_at.desc()).all()

def create_qa_session(db: Session, name: str = "", selected_paper_ids: list = None, top_k: int = 5) -> QASession:
    session_id = str(uuid.uuid4())[:8]
    session = QASession(
        session_id=session_id,
        name=name or f"会话_{session_id}",
        selected_paper_ids=str(selected_paper_ids) if selected_paper_ids else "",
        top_k=top_k,
        chat_history_json="[]"
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    return session

def get_qa_sessions(db: Session):
    return db.query(QASession).order_by(QASession.updated_at.desc()).all()

def get_qa_session_by_id(db: Session, session_id: str):
    return db.query(QASession).filter(QASession.session_id == session_id).first()

def update_qa_session(db: Session, session_id: str, updates: dict):
    session = db.query(QASession).filter(QASession.session_id == session_id).first()
    if session:
        for key, value in updates.items():
            setattr(session, key, value)
        session.updated_at = datetime.now()
        db.commit()
        db.refresh(session)
    return session

def delete_qa_session(db: Session, session_id: str):
    session = db.query(QASession).filter(QASession.session_id == session_id).first()
    if session:
        db.delete(session)
        db.commit()
    return session

def create_qa_history(db: Session, session_id: int, user_query: str, answer: str,
                      references: list = None, verification_result=None,
                      has_enough_evidence: bool = True, paper_id: int = None):
    history = QAHistory(
        session_id=session_id,
        user_query=user_query,
        answer=answer,
        references=references,
        verification_result=verification_result,
        has_enough_evidence=has_enough_evidence,
        paper_id=paper_id
    )
    db.add(history)
    db.commit()
    db.refresh(history)
    return history

def create_research_idea(db: Session, paper_ids: list, idea_data: dict,
                         verification_result=None, workflow_task_id=None) -> ResearchIdea:
    idea = ResearchIdea(
        paper_ids=str(paper_ids),
        idea_data=idea_data,
        verification_result=verification_result,
        workflow_task_id=workflow_task_id
    )
    db.add(idea)
    db.commit()
    db.refresh(idea)
    return idea

def create_experiment_plan(db: Session, idea_id: int, plan_data: dict,
                           verification_result=None, workflow_task_id=None) -> ExperimentPlan:
    plan = ExperimentPlan(
        idea_id=idea_id,
        plan_data=plan_data,
        verification_result=verification_result,
        workflow_task_id=workflow_task_id
    )
    db.add(plan)
    db.commit()
    db.refresh(plan)
    return plan

def get_system_setting(db: Session, key: str):
    return db.query(SystemSetting).filter(SystemSetting.key == key).first()

def set_system_setting(db: Session, key: str, value: str, description: str = ""):
    setting = db.query(SystemSetting).filter(SystemSetting.key == key).first()
    if setting:
        setting.value = value
        if description:
            setting.description = description
    else:
        setting = SystemSetting(key=key, value=value, description=description)
        db.add(setting)
    db.commit()
    db.refresh(setting)
    return setting

def get_system_settings(db: Session):
    return db.query(SystemSetting).all()

def update_system_settings(db: Session, settings_dict: dict):
    for key, value in settings_dict.items():
        set_system_setting(db, key, str(value))
    return True

def get_workflow_tasks(db: Session, limit: int = 10):
    return db.query(WorkflowTask).order_by(WorkflowTask.created_at.desc()).limit(limit).all()

def get_all_tasks(db: Session):
    return db.query(WorkflowTask).order_by(WorkflowTask.created_at.desc()).all()

def get_task_by_id(db: Session, task_id: str):
    return db.query(WorkflowTask).filter(WorkflowTask.task_id == task_id).first()

def get_agent_execution_logs(db: Session, task_id: str = None):
    query = db.query(AgentExecutionLog)
    if task_id:
        query = query.filter(AgentExecutionLog.task_id == task_id)
    return query.order_by(AgentExecutionLog.created_at.desc()).all()

def get_paper_count(db: Session):
    return db.query(Paper).count()

def get_recommendation_count_today(db: Session):
    today = datetime.now().date()
    return db.query(Recommendation).filter(
        Recommendation.created_at >= today
    ).count()

def get_qa_session_count(db: Session):
    return db.query(QASession).count()

def get_research_idea_count(db: Session):
    return db.query(ResearchIdea).count()

def create_paper_from_arxiv(db: Session, arxiv_data: dict):
    return create_paper(db, {
        "arxiv_id": arxiv_data.get("arxiv_id"),
        "title": arxiv_data.get("title"),
        "authors": arxiv_data.get("authors"),
        "abstract": arxiv_data.get("abstract"),
        "paper_url": arxiv_data.get("paper_url", arxiv_data.get("arxiv_url")),
        "pdf_url": arxiv_data.get("pdf_url"),
        "categories": arxiv_data.get("categories"),
        "submitted_date": arxiv_data.get("submitted_date"),
        "updated_date": arxiv_data.get("updated_date"),
        "source": "arxiv"
    })

def create_recommendation_feedback(db: Session, recommendation_id: int, feedback: str):
    existing = db.query(RecommendationFeedback).filter(
        RecommendationFeedback.paper_id == recommendation_id
    ).first()
    if existing:
        existing.feedback = feedback
    else:
        feedback_obj = RecommendationFeedback(
            paper_id=recommendation_id,
            liked=True if "有帮助" in feedback else False,
            feedback=feedback
        )
        db.add(feedback_obj)
    db.commit()
    return existing or feedback_obj

def get_recommendation_feedbacks(db: Session, recommendation_id: int = None):
    query = db.query(RecommendationFeedback)
    if recommendation_id:
        query = query.filter(RecommendationFeedback.recommendation_id == recommendation_id)
    return query.all()

def initialize_database(db: Session):
    try:
        db.execute("SELECT 1 FROM papers LIMIT 1")
    except Exception:
        from database.models import Base
        Base.metadata.create_all(db.bind)
        db.commit()
    return True