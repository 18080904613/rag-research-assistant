from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from database.models import Base
from services.config import config
import logging

logger = logging.getLogger(__name__)

engine = create_engine(f"sqlite:///{config.SQLITE_DATABASE_PATH}", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

def init_database():
    try:
        Base.metadata.create_all(bind=engine)
        # 迁移：为新字段添加列（如果不存在）
        with engine.connect() as conn:
            # QASession 新增字段
            for col, col_type in [("chat_history_json", "TEXT"), ("top_k", "INTEGER DEFAULT 5")]:
                try:
                    conn.exec_driver_sql(f"ALTER TABLE qa_sessions ADD COLUMN {col} {col_type}")
                except Exception:
                    pass  # 列已存在
            conn.commit()
        logger.info("Database initialized successfully")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        raise

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

init_database()