import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database.models import Paper, UserInterest, PaperSummary, Recommendation, Base
from database.crud import (
    create_paper,
    get_paper_by_id,
    get_paper_by_file_hash,
    delete_paper,
    create_user_interest,
    get_user_interests,
    update_user_interest,
    delete_user_interest,
    create_paper_summary,
    get_paper_summary,
    create_recommendation,
    get_recommendations
)
from datetime import datetime
import hashlib
import os

@pytest.fixture(scope="module")
def db():
    db_path = "./data/test_research_assistant.db"
    if os.path.exists(db_path):
        os.remove(db_path)
    
    os.makedirs("./data", exist_ok=True)
    
    engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    Base.metadata.create_all(engine)
    
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    db_session = TestingSessionLocal()
    
    yield db_session
    
    db_session.rollback()
    db_session.close()
    engine.dispose()
    
    if os.path.exists(db_path):
        os.remove(db_path)

@pytest.fixture(autouse=True)
def session_rollback(db):
    try:
        yield
    except Exception:
        db.rollback()
        raise

def test_database_initialization(db):
    assert True

def test_paper_insert_and_query(db):
    paper = Paper(
        title="Test Paper",
        authors="Test Author",
        abstract="Test abstract",
        arxiv_id="1234.56789",
        submitted_date=datetime.now()
    )
    db.add(paper)
    db.commit()
    
    retrieved = db.query(Paper).filter(Paper.title == "Test Paper").first()
    assert retrieved is not None
    assert retrieved.title == "Test Paper"
    assert retrieved.arxiv_id == "1234.56789"
    
    db.delete(paper)
    db.commit()

def test_paper_crud(db):
    file_hash = hashlib.md5(b"test content").hexdigest()
    
    paper = create_paper(db, {
        "title": "CRUD Test Paper",
        "authors": "CRUD Author",
        "abstract": "CRUD abstract",
        "arxiv_id": "9876.54321",
        "file_hash": file_hash
    })
    
    retrieved = get_paper_by_id(db, paper.id)
    assert retrieved is not None
    assert retrieved.title == "CRUD Test Paper"
    
    existing = get_paper_by_file_hash(db, file_hash)
    assert existing is not None
    
    delete_paper(db, paper.id)
    
    deleted = get_paper_by_id(db, paper.id)
    assert deleted is None

def test_user_interest_crud(db):
    interest = create_user_interest(db, "Test Interest", 5)
    assert interest is not None
    assert interest.name == "Test Interest"
    assert interest.weight == 5
    
    interests = get_user_interests(db)
    assert len(interests) >= 1
    
    updated = update_user_interest(db, interest.id, {"weight": 8})
    assert updated.weight == 8
    
    delete_user_interest(db, interest.id)
    
    remaining = get_user_interests(db)
    assert all(i.name != "Test Interest" for i in remaining)

def test_paper_summary(db):
    paper = create_paper(db, {
        "title": "Summary Test Paper",
        "authors": "Summary Author",
        "abstract": "Summary abstract"
    })
    
    summary = create_paper_summary(db, paper.id, {"research_background": "Test background"})
    assert summary is not None
    
    retrieved = get_paper_summary(db, paper.id)
    assert retrieved is not None
    
    delete_paper(db, paper.id)

def test_recommendation(db):
    paper = create_paper(db, {
        "title": "Recommendation Test Paper",
        "authors": "Rec Author",
        "abstract": "Rec abstract"
    })
    
    rec = create_recommendation(db, paper.id, 0.85)
    assert rec is not None
    assert rec.score == 0.85
    
    recs = get_recommendations(db)
    assert len(recs) >= 1
    
    delete_paper(db, paper.id)