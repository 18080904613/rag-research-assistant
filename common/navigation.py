import streamlit as st
from services.ollama_service import ollama_service
from services.config import config
from rag.vector_store import vector_store
from database.session import SessionLocal
from database.crud import get_paper_count
import logging

logger = logging.getLogger(__name__)

def _safe_get_counts():
    """安全获取统计数据，失败时返回默认值"""
    paper_count = 0
    doc_count = 0
    try:
        db = SessionLocal()
        try:
            paper_count = get_paper_count(db)
        finally:
            db.close()
    except Exception as e:
        logger.warning(f"获取论文数量失败: {e}")
    
    try:
        doc_count = vector_store.get_document_count()
    except Exception as e:
        logger.warning(f"获取文档数量失败: {e}")
    
    return paper_count, doc_count

def _safe_check_ollama():
    """安全检查Ollama连接状态"""
    try:
        return ollama_service.check_connection()
    except Exception:
        return {"connected": False, "error": "连接检查失败"}

def render_sidebar():
    st.sidebar.empty()
    with st.sidebar:
        st.html("""
        <div style="padding: 24px 20px; border-bottom: 1px solid #e2e8f0; margin-bottom: 20px;">
            <div style="font-size: 32px; margin-bottom: 8px;">📚</div>
            <h2 style="margin: 0 0 4px 0; font-size: 18px; font-weight: 700; color: #1e293b;">科研自助系统</h2>
            <p style="margin: 0; font-size: 12px; color: #64748b;">v1.0.0 | RAG多智能体协作</p>
        </div>
        """)
        
        # Ollama 状态（安全获取）
        ollama_status = _safe_check_ollama()
        ollama_connected = ollama_status.get("connected", False)
        status_color = "#10b981" if ollama_connected else "#ef4444"
        status_bg = "#f0fdf4" if ollama_connected else "#fef2f2"
        status_border = "#bbf7d0" if ollama_connected else "#fecaca"
        status_text = "Ollama已连接" if ollama_connected else "Ollama未连接"
        status_text_color = "#065f46" if ollama_connected else "#991b1b"
        
        st.html(f"""
        <div style="background-color: {status_bg}; border: 1px solid {status_border}; padding: 16px; border-radius: 12px; margin-bottom: 16px;">
            <div style="display: flex; align-items: center; margin-bottom: 10px;">
                <span style="width: 8px; height: 8px; border-radius: 50%; background-color: {status_color}; margin-right: 8px; animation: pulse 2s infinite;"></span>
                <span style="font-size: 13px; font-weight: 600; color: {status_text_color};">{status_text}</span>
            </div>
            <div style="font-size: 12px; color: #64748b; margin-bottom: 3px;">
                生成模型: <span style="color: #1e293b; font-weight: 500;">{config.OLLAMA_LLM_MODEL}</span>
            </div>
            <div style="font-size: 12px; color: #64748b;">
                嵌入模型: <span style="color: #1e293b; font-weight: 500;">{config.OLLAMA_EMBEDDING_MODEL}</span>
            </div>
        </div>
        """)
        
        # 系统统计（安全获取）
        paper_count, doc_count = _safe_get_counts()
        
        st.html(f"""
        <div style="background-color: #f8fafc; border: 1px solid #e2e8f0; padding: 16px; border-radius: 12px; margin-bottom: 20px;">
            <div style="font-size: 12px; font-weight: 500; color: #64748b; margin-bottom: 10px;">📊 系统统计</div>
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                <span style="font-size: 13px; color: #64748b;">论文数量</span>
                <span style="font-size: 18px; font-weight: 700; color: #6366f1;">{paper_count}</span>
            </div>
            <div style="display: flex; justify-content: space-between; align-items: center;">
                <span style="font-size: 13px; color: #64748b;">知识库文本块</span>
                <span style="font-size: 18px; font-weight: 700; color: #3b82f6;">{doc_count}</span>
            </div>
        </div>
        """)
        
        st.html("""
        <div style="font-size: 14px; font-weight: 600; color: #1e293b; margin-bottom: 12px; padding-left: 4px;">页面导航</div>
        """)
        
        nav_items = [
            ("app.py", "🏠 系统首页"),
            ("pages/01_rag_paper_dynamic.py", "🔍 RAG论文检索"),
            ("pages/02_daily_recommendation.py", "📅 每日论文推荐"),
            ("pages/03_research_interests.py", "🎯 研究兴趣设置"),
            ("pages/04_paper_upload.py", "📤 论文上传与阅读"),
            ("pages/05_knowledge_qa.py", "💬 论文知识库问答"),
            ("pages/06_paper_comparison.py", "🔄 多论文对比"),
            ("pages/07_research_idea.py", "💡 科研思路与实验设计"),
            ("pages/08_agent_logs.py", "📋 多智能体执行记录"),
            ("pages/09_system_settings.py", "⚙️ 系统设置")
        ]
        
        for page, label in nav_items:
            st.page_link(page, label=label, use_container_width=True)
        
        st.html("""
        <div style="margin-top: 24px; padding-top: 16px; border-top: 1px solid #e2e8f0;">
            <p style="font-size: 11px; color: #94a3b8; text-align: center;">
                🛡️ 本地运行 | 数据安全
            </p>
        </div>
        """)