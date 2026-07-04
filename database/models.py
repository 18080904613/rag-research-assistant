from sqlalchemy import (
    Column, Integer, String, Text, DateTime, Boolean, Float,
    ForeignKey, JSON, UniqueConstraint, Index
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship
from datetime import datetime

Base = declarative_base()

class Paper(Base):
    __tablename__ = "papers"
    
    id = Column(Integer, primary_key=True)
    arxiv_id = Column(String(100), unique=True, nullable=True)
    title = Column(String(500), nullable=False)
    authors = Column(String(1000))
    abstract = Column(Text)
    paper_url = Column(String(500))
    pdf_url = Column(String(500))
    pdf_local_path = Column(String(500))
    categories = Column(String(500))
    comments = Column(String(500))
    journal_ref = Column(String(500))
    doi = Column(String(200))
    submitted_date = Column(DateTime)
    updated_date = Column(DateTime)
    file_hash = Column(String(64), unique=True, nullable=True)
    source = Column(String(50))
    is_favorite = Column(Boolean, default=False)
    is_indexed = Column(Boolean, default=False)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    chunks = relationship("PaperChunk", back_populates="paper", cascade="all, delete-orphan")
    summaries = relationship("PaperSummary", back_populates="paper")
    recommendations = relationship("Recommendation", back_populates="paper")
    recommendation_feedbacks = relationship("RecommendationFeedback", back_populates="paper")
    qa_history = relationship("QAHistory", back_populates="paper")
    
    __table_args__ = (
        UniqueConstraint('title', 'authors', name='uq_paper_title_authors'),
    )

class PaperChunk(Base):
    __tablename__ = "paper_chunks"
    
    id = Column(Integer, primary_key=True)
    paper_id = Column(Integer, ForeignKey("papers.id", ondelete="CASCADE"))
    chunk_id = Column(String(100), unique=True)
    text = Column(Text)
    page_number = Column(Integer)
    section_name = Column(String(200))
    chunk_index = Column(Integer)
    word_count = Column(Integer)
    created_at = Column(DateTime, default=datetime.now)
    
    paper = relationship("Paper", back_populates="chunks")
    
    __table_args__ = (
        Index('idx_paper_chunks_paper_id', 'paper_id'),
    )

class UserInterest(Base):
    __tablename__ = "user_interests"
    
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False, unique=True)
    weight = Column(Float, default=1.0)
    embedding = Column(JSON)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)

class PaperSummary(Base):
    __tablename__ = "paper_summaries"
    
    id = Column(Integer, primary_key=True)
    paper_id = Column(Integer, ForeignKey("papers.id", ondelete="CASCADE"))
    summary_data = Column(JSON)
    verification_result = Column(JSON)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    paper = relationship("Paper", back_populates="summaries")
    
    __table_args__ = (
        UniqueConstraint('paper_id', name='uq_paper_summary'),
    )

class Recommendation(Base):
    __tablename__ = "recommendations"
    
    id = Column(Integer, primary_key=True)
    paper_id = Column(Integer, ForeignKey("papers.id", ondelete="CASCADE"))
    workflow_task_id = Column(Integer, ForeignKey("workflow_tasks.id"))
    recommendation_data = Column(JSON)
    score = Column(Float)
    embedding_similarity = Column(Float)
    keyword_match_score = Column(Float)
    freshness_score = Column(Float)
    verification_result = Column(JSON)
    created_at = Column(DateTime, default=datetime.now)
    
    paper = relationship("Paper", back_populates="recommendations")
    task = relationship("WorkflowTask")

class RecommendationFeedback(Base):
    __tablename__ = "recommendation_feedback"
    
    id = Column(Integer, primary_key=True)
    paper_id = Column(Integer, ForeignKey("papers.id", ondelete="CASCADE"))
    liked = Column(Boolean)
    feedback = Column(Text)
    created_at = Column(DateTime, default=datetime.now)
    
    paper = relationship("Paper", back_populates="recommendation_feedbacks")

class QASession(Base):
    __tablename__ = "qa_sessions"
    
    id = Column(Integer, primary_key=True)
    session_id = Column(String(50), unique=True)
    name = Column(String(100))
    selected_paper_ids = Column(String(500))
    chat_history_json = Column(Text)
    top_k = Column(Integer, default=5)
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)
    
    history = relationship("QAHistory", back_populates="session")

class QAHistory(Base):
    __tablename__ = "qa_history"
    
    id = Column(Integer, primary_key=True)
    session_id = Column(Integer, ForeignKey("qa_sessions.id", ondelete="CASCADE"))
    paper_id = Column(Integer, ForeignKey("papers.id", ondelete="CASCADE"))
    user_query = Column(Text, nullable=False)
    answer = Column(Text)
    references = Column(JSON)
    verification_result = Column(JSON)
    has_enough_evidence = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.now)
    
    session = relationship("QASession", back_populates="history")
    paper = relationship("Paper", back_populates="qa_history")

class ResearchIdea(Base):
    __tablename__ = "research_ideas"
    
    id = Column(Integer, primary_key=True)
    workflow_task_id = Column(Integer, ForeignKey("workflow_tasks.id"))
    paper_ids = Column(String(500))
    idea_data = Column(JSON)
    verification_result = Column(JSON)
    created_at = Column(DateTime, default=datetime.now)

class ExperimentPlan(Base):
    __tablename__ = "experiment_plans"
    
    id = Column(Integer, primary_key=True)
    idea_id = Column(Integer, ForeignKey("research_ideas.id", ondelete="CASCADE"))
    workflow_task_id = Column(Integer, ForeignKey("workflow_tasks.id"))
    plan_data = Column(JSON)
    verification_result = Column(JSON)
    created_at = Column(DateTime, default=datetime.now)

class WorkflowTask(Base):
    __tablename__ = "workflow_tasks"
    
    id = Column(Integer, primary_key=True)
    task_id = Column(String(50), unique=True)
    task_type = Column(String(50))
    status = Column(String(20), default="pending")
    input_data = Column(JSON)
    output_data = Column(JSON)
    error_message = Column(Text)
    created_at = Column(DateTime, default=datetime.now)
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    
    logs = relationship("AgentExecutionLog", back_populates="task")

class AgentExecutionLog(Base):
    __tablename__ = "agent_execution_logs"
    
    id = Column(Integer, primary_key=True)
    task_id = Column(String(50))
    workflow_task_id = Column(Integer, ForeignKey("workflow_tasks.id", ondelete="CASCADE"))
    agent_name = Column(String(100))
    call_order = Column(Integer)
    input_summary = Column(Text)
    output_summary = Column(Text)
    status = Column(String(20), default="pending")
    duration = Column(Float)
    error_message = Column(Text)
    verification_result = Column(JSON)
    started_at = Column(DateTime)
    completed_at = Column(DateTime)
    created_at = Column(DateTime, default=datetime.now)
    
    task = relationship("WorkflowTask", back_populates="logs")

class SystemSetting(Base):
    __tablename__ = "system_settings"
    
    id = Column(Integer, primary_key=True)
    key = Column(String(100), nullable=False, unique=True)
    value = Column(String(500))
    description = Column(String(500))
    created_at = Column(DateTime, default=datetime.now)
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now)