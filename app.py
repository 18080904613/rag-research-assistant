import streamlit as st
import threading
import subprocess
import time
from database.session import SessionLocal, init_database
from database.crud import (
    get_paper_count,
    get_recommendation_count_today,
    get_qa_session_count,
    get_workflow_tasks,
    get_indexed_papers,
    get_research_idea_count,
    get_papers,
)
from services.ollama_service import ollama_service
from services.arxiv_service import arxiv_service
from services.config import config
from services.task_manager import task_manager
from rag.vector_store import vector_store
from common.navigation import render_sidebar
from common.ui_components import (
    load_custom_css, stat_card, paper_card,
    render_page_header, render_info_box, render_empty_state,
    render_page_guide
)

st.set_page_config(
    page_title="面向RAG领域的多智能体协作科研自助系统",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded"
)

init_database()
load_custom_css()

# ============================================================
# 启动后台任务服务
# ============================================================
def start_background_server():
    import sys
    server_path = "services/background_task_server.py"
    process = subprocess.Popen([
        sys.executable, "-m", "uvicorn",
        server_path.replace("/", ".").replace(".py", "") + ":app",
        "--host", "127.0.0.1",
        "--port", "8000",
        "--reload",
    ], cwd="E:\\my\\课程\\软件工程理论基础\\科研系统\\rag_multi_agent_research_assistant",
       stdout=subprocess.PIPE,
       stderr=subprocess.PIPE)
    return process


if "background_server_started" not in st.session_state:
    st.session_state.background_server_started = True
    try:
        # 先尝试连接现有服务
        import requests
        try:
            resp = requests.get("http://127.0.0.1:8000/api/health", timeout=2)
            if resp.status_code == 200:
                st.session_state.background_server_running = True
            else:
                raise Exception("服务未就绪")
        except Exception:
            # 启动新服务
            server_thread = threading.Thread(target=start_background_server, daemon=True)
            server_thread.start()
            time.sleep(3)
            st.session_state.background_server_running = True
    except Exception:
        st.session_state.background_server_running = False


render_sidebar()

render_page_header(
    "📚 面向RAG领域的多智能体协作科研自助系统",
    "基于多智能体协作的科研助手，整合arXiv论文检索、RAG知识库问答、论文推荐和科研思路生成功能，所有文本生成和向量化均通过本地Ollama完成。"
)

# ====== 快速开始指南 ======
st.html("""
<div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 28px 32px; border-radius: 16px; margin-bottom: 24px; box-shadow: 0 8px 20px rgba(102, 126, 234, 0.25);">
    <div style="display: flex; align-items: center; gap: 12px; margin-bottom: 20px;">
        <span style="font-size: 32px;">🚀</span>
        <div>
            <div style="font-size: 20px; font-weight: 700; color: white;">快速开始</div>
            <div style="font-size: 13px; color: rgba(255,255,255,0.8);">4步开启您的科研之旅</div>
        </div>
    </div>
    <div style="display: grid; grid-template-columns: repeat(4, 1fr); gap: 16px;">
        <div style="background: rgba(255,255,255,0.15); backdrop-filter: blur(10px); padding: 20px; border-radius: 12px; border: 1px solid rgba(255,255,255,0.2);">
            <div style="width: 32px; height: 32px; background: white; color: #667eea; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-weight: 700; font-size: 16px; margin-bottom: 12px;">1</div>
            <div style="font-size: 14px; font-weight: 600; color: white; margin-bottom: 6px;">配置模型</div>
            <div style="font-size: 12px; color: rgba(255,255,255,0.8); line-height: 1.5;">在「系统设置」中确认Ollama连接，安装所需模型</div>
        </div>
        <div style="background: rgba(255,255,255,0.15); backdrop-filter: blur(10px); padding: 20px; border-radius: 12px; border: 1px solid rgba(255,255,255,0.2);">
            <div style="width: 32px; height: 32px; background: white; color: #667eea; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-weight: 700; font-size: 16px; margin-bottom: 12px;">2</div>
            <div style="font-size: 14px; font-weight: 600; color: white; margin-bottom: 6px;">搜索论文</div>
            <div style="font-size: 12px; color: rgba(255,255,255,0.8); line-height: 1.5;">在「RAG论文检索」中搜索arXiv论文并保存到本地数据库</div>
        </div>
        <div style="background: rgba(255,255,255,0.15); backdrop-filter: blur(10px); padding: 20px; border-radius: 12px; border: 1px solid rgba(255,255,255,0.2);">
            <div style="width: 32px; height: 32px; background: white; color: #667eea; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-weight: 700; font-size: 16px; margin-bottom: 12px;">3</div>
            <div style="font-size: 14px; font-weight: 600; color: white; margin-bottom: 6px;">上传与阅读</div>
            <div style="font-size: 12px; color: rgba(255,255,255,0.8); line-height: 1.5;">在「论文上传与阅读」中上传PDF，系统自动解析并向量化</div>
        </div>
        <div style="background: rgba(255,255,255,0.15); backdrop-filter: blur(10px); padding: 20px; border-radius: 12px; border: 1px solid rgba(255,255,255,0.2);">
            <div style="width: 32px; height: 32px; background: white; color: #667eea; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-weight: 700; font-size: 16px; margin-bottom: 12px;">4</div>
            <div style="font-size: 14px; font-weight: 600; color: white; margin-bottom: 6px;">智能问答</div>
            <div style="font-size: 12px; color: rgba(255,255,255,0.8); line-height: 1.5;">在「知识库问答」中基于已入库论文进行RAG问答</div>
        </div>
    </div>
</div>
""")

# ====== 系统状态卡片（紧凑现代版） ======
st.html("""
<div style="font-size: 14px; font-weight: 600; color: #1e293b; margin-bottom: 12px;">📊 系统概览</div>
""")

db = SessionLocal()

try:
    # 安全获取系统状态
    try:
        ollama_status = ollama_service.check_connection()
        ollama_connected = ollama_status.get("connected", False)
    except Exception:
        ollama_connected = False

    try:
        arxiv_connected = arxiv_service.check_connection()
    except Exception:
        arxiv_connected = False

    # 安全获取统计数据
    try:
        paper_count_val = get_paper_count(db)
    except Exception:
        paper_count_val = 0

    try:
        indexed_count = len(get_indexed_papers(db))
    except Exception:
        indexed_count = 0

    try:
        doc_count_val = vector_store.get_document_count()
    except Exception:
        doc_count_val = 0

    try:
        rec_count = get_recommendation_count_today(db)
    except Exception:
        rec_count = 0

    try:
        qa_count = get_qa_session_count(db)
    except Exception:
        qa_count = 0

    try:
        idea_count = get_research_idea_count(db)
    except Exception:
        idea_count = 0

    # 状态卡片行
    ollama_dot = "#10b981" if ollama_connected else "#ef4444"
    ollama_text = "已连接" if ollama_connected else "未连接"
    ollama_icon = "✅" if ollama_connected else "⚠️"
    ollama_row_bg = "#f0fdf4" if ollama_connected else "#fef2f2"
    ollama_row_color = "#065f46" if ollama_connected else "#991b1b"

    arxiv_dot = "#10b981" if arxiv_connected else "#ef4444"
    arxiv_text = "可访问" if arxiv_connected else "不可达"
    arxiv_icon = "✅" if arxiv_connected else "⚠️"
    arxiv_row_bg = "#f0fdf4" if arxiv_connected else "#fef2f2"
    arxiv_row_color = "#065f46" if arxiv_connected else "#991b1b"

    st.html(f"""
    <div style="display: flex; gap: 16px; margin-bottom: 24px; flex-wrap: wrap;">
        <!-- 连接状态卡片 -->
        <div style="background-color: #ffffff; padding: 18px; border-radius: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.06); flex: 1; min-width: 220px; border: 1px solid #e2e8f0;">
            <div style="font-size: 12px; font-weight: 600; color: #64748b; text-transform: uppercase; letter-spacing: 0.5px; margin-bottom: 14px;">🔌 服务状态</div>
            <div style="display: flex; flex-direction: column; gap: 10px;">
                <div style="background-color: {ollama_row_bg}; padding: 10px 12px; border-radius: 8px; display: flex; align-items: center; gap: 10px;">
                    <span style="width: 8px; height: 8px; border-radius: 50%; background-color: {ollama_dot}; flex-shrink: 0; animation: pulse 2s infinite;"></span>
                    <div style="flex: 1;">
                        <div style="font-size: 13px; font-weight: 600; color: {ollama_row_color};">Ollama {ollama_icon}</div>
                        <div style="font-size: 11px; color: #64748b;">{ollama_text}</div>
                    </div>
                </div>
                <div style="background-color: {arxiv_row_bg}; padding: 10px 12px; border-radius: 8px; display: flex; align-items: center; gap: 10px;">
                    <span style="width: 8px; height: 8px; border-radius: 50%; background-color: {arxiv_dot}; flex-shrink: 0;"></span>
                    <div style="flex: 1;">
                        <div style="font-size: 13px; font-weight: 600; color: {arxiv_row_color};">arXiv {arxiv_icon}</div>
                        <div style="font-size: 11px; color: #64748b;">{arxiv_text}</div>
                    </div>
                </div>
                <div style="background-color: #f8fafc; padding: 10px 12px; border-radius: 8px;">
                    <div style="font-size: 11px; color: #64748b; margin-bottom: 2px;">生成模型</div>
                    <div style="font-size: 13px; font-weight: 600; color: #1e293b;">{config.OLLAMA_LLM_MODEL}</div>
                </div>
                <div style="background-color: #f8fafc; padding: 10px 12px; border-radius: 8px;">
                    <div style="font-size: 11px; color: #64748b; margin-bottom: 2px;">嵌入模型</div>
                    <div style="font-size: 13px; font-weight: 600; color: #1e293b;">{config.OLLAMA_EMBEDDING_MODEL}</div>
                </div>
            </div>
        </div>

        <!-- 统计卡片 -->
        <div style="background-color: #ffffff; padding: 18px; border-radius: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.06); flex: 3; min-width: 400px; border: 1px solid #e2e8f0;">
            <div style="font-size: 12px; font-weight: 600; color: #64748b; text-transform: uppercase; letter-spacing: 0.5px; margin-bottom: 14px;">📈 数据统计</div>
            <div style="display: grid; grid-template-columns: repeat(6, 1fr); gap: 10px;">
                <div style="background: linear-gradient(135deg, #6366f1 0%, #4f46e5 100%); padding: 16px 12px; border-radius: 10px; color: white; text-align: center;">
                    <div style="font-size: 26px; font-weight: 700; line-height: 1.2;">{paper_count_val}</div>
                    <div style="font-size: 11px; opacity: 0.9; margin-top: 4px;">论文总数</div>
                </div>
                <div style="background: linear-gradient(135deg, #10b981 0%, #059669 100%); padding: 16px 12px; border-radius: 10px; color: white; text-align: center;">
                    <div style="font-size: 26px; font-weight: 700; line-height: 1.2;">{indexed_count}</div>
                    <div style="font-size: 11px; opacity: 0.9; margin-top: 4px;">已索引</div>
                </div>
                <div style="background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%); padding: 16px 12px; border-radius: 10px; color: white; text-align: center;">
                    <div style="font-size: 26px; font-weight: 700; line-height: 1.2;">{doc_count_val}</div>
                    <div style="font-size: 11px; opacity: 0.9; margin-top: 4px;">文本块</div>
                </div>
                <div style="background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%); padding: 16px 12px; border-radius: 10px; color: white; text-align: center;">
                    <div style="font-size: 26px; font-weight: 700; line-height: 1.2;">{rec_count}</div>
                    <div style="font-size: 11px; opacity: 0.9; margin-top: 4px;">今日推荐</div>
                </div>
                <div style="background: linear-gradient(135deg, #06b6d4 0%, #0891b2 100%); padding: 16px 12px; border-radius: 10px; color: white; text-align: center;">
                    <div style="font-size: 26px; font-weight: 700; line-height: 1.2;">{qa_count}</div>
                    <div style="font-size: 11px; opacity: 0.9; margin-top: 4px;">历史问答</div>
                </div>
                <div style="background: linear-gradient(135deg, #ec4899 0%, #db2777 100%); padding: 16px 12px; border-radius: 10px; color: white; text-align: center;">
                    <div style="font-size: 26px; font-weight: 700; line-height: 1.2;">{idea_count}</div>
                    <div style="font-size: 11px; opacity: 0.9; margin-top: 4px;">科研思路</div>
                </div>
            </div>
        </div>
    </div>
    """)

    # ====== 快速入口 ======
    st.html("""
    <div style="font-size: 14px; font-weight: 600; color: #1e293b; margin-bottom: 12px;">🚀 快速入口</div>
    """)
    quick_cols = st.columns(6)
    quick_items = [
        ("01_rag_paper_dynamic.py", "🔍", "RAG论文检索", "搜索arXiv论文"),
        ("02_daily_recommendation.py", "📅", "每日论文推荐", "个性化推荐"),
        ("04_paper_upload.py", "📤", "论文上传与阅读", "PDF解析与总结"),
        ("05_knowledge_qa.py", "💬", "知识库问答", "RAG智能问答"),
        ("06_paper_comparison.py", "🔄", "多论文对比", "横向比较分析"),
        ("07_research_idea.py", "💡", "科研思路", "创新点与实验设计"),
    ]
    for i, (page, icon, title, desc) in enumerate(quick_items):
        with quick_cols[i]:
            st.page_link(f"pages/{page}", label=f"{icon} {title}", help=desc, use_container_width=True)

    st.markdown("---")

    # ====== 最近活动时间线 + 多智能体架构 ======
    col_left, col_right = st.columns([2, 1])

    with col_left:
        st.html("""
        <div style="font-size: 14px; font-weight: 600; color: #1e293b; margin-bottom: 12px;">📋 最近活动</div>
        """)

        # 加载状态和错误处理
        recent_tasks_loaded = False
        recent_tasks_error = False
        recent_tasks = []

        try:
            with st.spinner("加载最近活动..."):
                recent_tasks = get_workflow_tasks(db, limit=8)
            recent_tasks_loaded = True
        except Exception:
            recent_tasks_error = True

        if recent_tasks_error:
            st.error("⚠️ 加载最近活动失败，请检查数据库连接")
            col_retry1, _ = st.columns([1, 4])
            with col_retry1:
                if st.button("🔄 重试加载", key="retry_recent_tasks"):
                    st.rerun()
        elif recent_tasks and recent_tasks_loaded:
            # 时间线样式
            timeline_items = []
            status_map = {
                "success": ("#10b981", "成功", "✅"),
                "completed": ("#10b981", "已完成", "✅"),
                "failed": ("#ef4444", "失败", "❌"),
                "pending": ("#f59e0b", "等待中", "⏳"),
                "running": ("#3b82f6", "运行中", "🔄"),
            }
            for task in recent_tasks:
                dot_color, status_text, status_icon = status_map.get(task.status, ("#94a3b8", task.status, "•"))
                task_type = (task.task_type or "").replace("_", " ").title()
                created_str = task.created_at.strftime("%m-%d %H:%M") if task.created_at else "--"
                task_id_short = (task.task_id or "")[:8]
                # 计算耗时
                duration_str = ""
                if task.started_at and task.completed_at:
                    dur = (task.completed_at - task.started_at).total_seconds()
                    if dur < 60:
                        duration_str = f" · {int(dur)}秒"
                    elif dur < 3600:
                        duration_str = f" · {int(dur//60)}分{int(dur%60)}秒"
                timeline_items.append(f"""
                <div style="display: flex; align-items: flex-start; gap: 12px; padding: 10px 0; border-bottom: 1px solid #f1f5f9;">
                    <div style="flex-shrink: 0; width: 10px; height: 10px; border-radius: 50%; background-color: {dot_color}; margin-top: 6px; box-shadow: 0 0 0 3px {dot_color}20;"></div>
                    <div style="flex: 1; min-width: 0;">
                        <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 2px;">
                            <span style="font-size: 13px; font-weight: 600; color: #1e293b;">{task_type}</span>
                            <span style="font-size: 11px; color: {dot_color}; background-color: {dot_color}15; padding: 2px 8px; border-radius: 10px; font-weight: 500;">{status_icon} {status_text}</span>
                        </div>
                        <div style="font-size: 11px; color: #94a3b8;">ID: {task_id_short} · {created_str}{duration_str}</div>
                    </div>
                </div>
                """)

            st.html(f"""
            <div style="background-color: #ffffff; padding: 16px 20px; border-radius: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.06); border: 1px solid #e2e8f0; max-height: 420px; overflow-y: auto;">
                {"".join(timeline_items)}
            </div>
            """)
        elif recent_tasks_loaded:
            st.html("""
            <div style="text-align: center; padding: 40px 20px; background-color: #ffffff; border-radius: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.06); border: 1px solid #e2e8f0;">
                <div style="font-size: 48px; margin-bottom: 12px; opacity: 0.5;">📝</div>
                <div style="font-size: 14px; font-weight: 600; color: #1e293b; margin-bottom: 6px;">暂无活动记录</div>
                <div style="font-size: 12px; color: #94a3b8;">开始使用左侧导航栏的各项功能，活动记录将在此显示</div>
            </div>
            """)

    with col_right:
        st.html("""
        <div style="font-size: 14px; font-weight: 600; color: #1e293b; margin-bottom: 12px;">🤖 多智能体架构</div>
        """)

        # 更美观的Agent架构展示
        agents_data = [
            ("🎯", "Coordinator", "调度协调", "#10b981", "#065f46"),
            ("🔍", "PaperSearch", "论文检索", "#3b82f6", "#1e40af"),
            ("📅", "Recommendation", "推荐引擎", "#f59e0b", "#92400e"),
            ("📖", "PaperReader", "论文阅读", "#6366f1", "#4f46e5"),
            ("💬", "KnowledgeQA", "知识问答", "#06b6d4", "#0891b2"),
            ("🔄", "Comparison", "论文对比", "#f59e0b", "#92400e"),
            ("💡", "ResearchIdea", "思路生成", "#ec4899", "#db2777"),
            ("⚗️", "Experiment", "实验设计", "#3b82f6", "#1e40af"),
            ("✅", "Verification", "结果验证", "#10b981", "#065f46"),
        ]

        agents_html = "".join([
            f'<div style="background-color: {bg}15; padding: 10px; border-radius: 8px; text-align: center; border: 1px solid {bg}30;">'
            f'<div style="font-size: 20px; margin-bottom: 4px;">{icon}</div>'
            f'<div style="font-size: 11px; font-weight: 600; color: {color}; line-height: 1.3;">{name}</div>'
            f'<div style="font-size: 10px; color: #94a3b8; margin-top: 2px;">{role}</div>'
            f'</div>'
            for icon, name, role, bg, color in agents_data
        ])

        st.html(f"""
        <div style="background-color: #ffffff; padding: 18px; border-radius: 12px; box-shadow: 0 2px 8px rgba(0,0,0,0.06); border: 1px solid #e2e8f0;">
            <p style="font-size: 12px; color: #64748b; margin-bottom: 14px; text-align: center;">
                系统由 <strong style="color: #6366f1;">9个协作Agent</strong> 组成，通过 LangGraph 工作流协调执行
            </p>
            <div style="display: grid; grid-template-columns: repeat(2, 1fr); gap: 8px;">
                {agents_html}
            </div>
            <div style="margin-top: 12px; text-align: center; padding-top: 10px; border-top: 1px solid #f1f5f9;">
                <span style="font-size: 11px; color: #94a3b8;">🔄 Coordinator → 各Agent → 结果汇总</span>
            </div>
        </div>
        """)

    st.markdown("---")

    # ====== 最近论文 ======
    st.html("""
    <div style="font-size: 14px; font-weight: 600; color: #1e293b; margin-bottom: 12px;">📄 最近加入的论文</div>
    """)

    recent_papers_loaded = False
    recent_papers_error = False
    recent_papers = []

    try:
        with st.spinner("加载论文..."):
            recent_papers = get_papers(db, limit=3)
        recent_papers_loaded = True
    except Exception:
        recent_papers_error = True

    if recent_papers_error:
        st.error("⚠️ 加载论文列表失败，请检查数据库连接")
        col_retry2, _ = st.columns([1, 4])
        with col_retry2:
            if st.button("🔄 重试加载", key="retry_recent_papers"):
                st.rerun()
    elif recent_papers and recent_papers_loaded:
        paper_cols = st.columns(3)
        for i, paper in enumerate(recent_papers):
            with paper_cols[i % 3]:
                try:
                    paper_card(paper, show_actions=True)
                except Exception:
                    st.error(f"渲染论文卡片失败")
    elif recent_papers_loaded:
        render_empty_state("📚", "暂无论文", "您可以通过「RAG论文检索」搜索论文，或通过「论文上传与阅读」上传本地PDF。")

    st.markdown("---")

    # ====== 主要工作流 ======
    st.html("""
    <div style="font-size: 14px; font-weight: 600; color: #1e293b; margin-bottom: 12px;">🔄 主要工作流</div>
    """)
    workflows_data = [
        ("📅", "每日推荐", "根据研究兴趣，自动从arXiv检索并推荐最新相关论文", "搜索→嵌入→相似度→推荐→验证", "#6366f1", "#4f46e5"),
        ("📖", "论文阅读", "上传PDF后自动解析、切分、向量化并生成结构化总结", "上传→解析→切分→向量化→总结", "#10b981", "#059669"),
        ("💬", "知识库问答", "基于已入库论文进行RAG问答，提供可追溯的证据引用", "提问→检索→生成→验证→引用", "#3b82f6", "#2563eb"),
        ("💡", "科研思路", "分析多篇论文，识别研究空白，生成创新点和实验方案", "阅读→对比→分析→生成→实验方案", "#f59e0b", "#d97706"),
    ]
    wf_cols = st.columns(4)
    for i, (icon, title, desc, flow, color1, color2) in enumerate(workflows_data):
        with wf_cols[i]:
            st.html(f"""
            <div style="background: linear-gradient(135deg, {color1} 0%, {color2} 100%); padding: 24px; border-radius: 12px; color: white; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1);">
                <div style="font-size: 36px; margin-bottom: 12px;">{icon}</div>
                <h4 style="margin: 0 0 8px 0; font-size: 16px;">{title}</h4>
                <p style="font-size: 13px; opacity: 0.9; margin: 0; line-height: 1.5;">{desc}</p>
                <div style="margin-top: 12px; font-size: 12px; opacity: 0.8;">{flow}</div>
            </div>
            """)

finally:
    db.close()