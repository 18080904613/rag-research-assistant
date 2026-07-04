import streamlit as st
import json
import uuid
import time
from datetime import datetime
from database.session import SessionLocal
from database.models import QASession
from database.crud import (
    get_all_papers, create_qa_session, get_qa_sessions, get_qa_session_by_id,
    update_qa_session, delete_qa_session, create_qa_history
)
from services.qa_processing import process_knowledge_qa
from services.task_manager import task_manager
from rag.vector_store import vector_store
from services.config import config
from common.navigation import render_sidebar
from common.ui_components import (
    load_custom_css, render_empty_state, render_info_box
)

st.set_page_config(page_title="论文知识库问答", layout="wide")
load_custom_css()
render_sidebar()

# ============================================================
# 数据库辅助函数
# ============================================================
def load_sessions():
    db = SessionLocal()
    try:
        return get_qa_sessions(db)
    finally:
        db.close()

def load_session_data(session_id):
    db = SessionLocal()
    try:
        return get_qa_session_by_id(db, session_id)
    finally:
        db.close()

def save_session_to_db(session_id, name, selected_papers, top_k, chat_history):
    db = SessionLocal()
    try:
        update_qa_session(db, session_id, {
            "name": name,
            "selected_paper_ids": str(selected_papers),
            "top_k": top_k,
            "chat_history_json": json.dumps(chat_history, ensure_ascii=False, default=str)
        })
    finally:
        db.close()

def delete_session_from_db(session_id):
    db = SessionLocal()
    try:
        delete_qa_session(db, session_id)
    finally:
        db.close()

def create_session_in_db(name, selected_papers, top_k):
    db = SessionLocal()
    try:
        return create_qa_session(db, name, selected_papers, top_k)
    finally:
        db.close()

# ============================================================
# Session State 初始化
# ============================================================
if "qa_chat_history" not in st.session_state:
    st.session_state.qa_chat_history = []
if "qa_selected_papers" not in st.session_state:
    st.session_state.qa_selected_papers = []
if "qa_current_session_id" not in st.session_state:
    st.session_state.qa_current_session_id = None
if "qa_current_session_name" not in st.session_state:
    st.session_state.qa_current_session_name = "新会话"
if "qa_top_k" not in st.session_state:
    st.session_state.qa_top_k = config.TOP_K_RETRIEVAL
if "qa_thinking" not in st.session_state:
    st.session_state.qa_thinking = False
if "qa_show_params" not in st.session_state:
    st.session_state.qa_show_params = True
if "qa_rename_target" not in st.session_state:
    st.session_state.qa_rename_target = None
if "qa_confirm_delete" not in st.session_state:
    st.session_state.qa_confirm_delete = None
if "qa_running_tasks" not in st.session_state:
    st.session_state.qa_running_tasks = []

# ============================================================
# 页面标题
# ============================================================
st.html("""
<div style="margin-bottom: 16px;">
    <h1 style="font-size: 22px; font-weight: 700; color: #1e293b; margin: 0 0 4px 0;">💬 论文知识库问答</h1>
    <p style="font-size: 13px; color: #64748b; margin: 0;">基于RAG的智能问答系统，所有回答均有论文证据支撑</p>
</div>
""")

# ============================================================
# 加载论文列表
# ============================================================
db_papers = SessionLocal()
try:
    all_papers = get_all_papers(db_papers)
finally:
    db_papers.close()

# ============================================================
# 主布局：左侧会话栏 + 右侧聊天区
# ============================================================
col_session, col_chat = st.columns([1, 3.5])

# ────────────────────────────────────────────
# 左侧：会话管理栏
# ────────────────────────────────────────────
with col_session:
    st.html("""
    <div style="background-color: #ffffff; padding: 16px; border-radius: 12px; box-shadow: 0 1px 3px rgba(0,0,0,0.08); margin-bottom: 12px;">
        <div style="font-size: 14px; font-weight: 600; color: #1e293b; margin-bottom: 12px;">💾 历史会话</div>
    """)

    # 新建会话按钮
    if st.button("➕ 新建会话", use_container_width=True, key="new_session_btn"):
        # 先保存当前会话
        if st.session_state.qa_current_session_id:
            save_session_to_db(
                st.session_state.qa_current_session_id,
                st.session_state.qa_current_session_name,
                st.session_state.qa_selected_papers,
                st.session_state.qa_top_k,
                st.session_state.qa_chat_history
            )
        # 创建新会话
        new_session = create_session_in_db("新会话", [], config.TOP_K_RETRIEVAL)
        st.session_state.qa_current_session_id = new_session.session_id
        st.session_state.qa_current_session_name = "新会话"
        st.session_state.qa_chat_history = []
        st.session_state.qa_selected_papers = []
        st.session_state.qa_top_k = config.TOP_K_RETRIEVAL
        st.rerun()

    st.html("</div>")

    # 加载会话列表
    sessions = load_sessions()

    if sessions:
        st.html("""
        <div style="max-height: 400px; overflow-y: auto; padding-right: 4px;">
        """)
        for s in sessions:
            is_current = s.session_id == st.session_state.qa_current_session_id
            bg = "#e0e7ff" if is_current else "#f8fafc"
            border = "#6366f1" if is_current else "#e2e8f0"
            msg_count = 0
            try:
                history = json.loads(s.chat_history_json or "[]")
                msg_count = len(history)
            except:
                msg_count = 0

            created_str = s.created_at.strftime("%m-%d %H:%M") if s.created_at else ""
            updated_str = s.updated_at.strftime("%m-%d %H:%M") if s.updated_at else ""

            # 会话卡片
            st.html(f"""
            <div style="background-color: {bg}; border: 1px solid {border}; border-radius: 8px; padding: 10px 12px; margin-bottom: 6px; cursor: pointer; transition: all 0.15s;"
                 onclick="document.getElementById('session_btn_{s.session_id}').click();">
                <div style="display: flex; justify-content: space-between; align-items: flex-start;">
                    <div style="flex: 1; min-width: 0;">
                        <div style="font-size: 13px; font-weight: 600; color: #1e293b; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;" title="{s.name}">
                            {s.name}
                        </div>
                        <div style="font-size: 11px; color: #94a3b8; margin-top: 2px;">
                            {msg_count} 条消息 · {updated_str}
                        </div>
                    </div>
                </div>
            </div>
            """)

            # 隐藏按钮用于点击切换
            if st.button("切换", key=f"session_btn_{s.session_id}", label_visibility="collapsed"):
                # 保存当前会话
                if st.session_state.qa_current_session_id and st.session_state.qa_current_session_id != s.session_id:
                    save_session_to_db(
                        st.session_state.qa_current_session_id,
                        st.session_state.qa_current_session_name,
                        st.session_state.qa_selected_papers,
                        st.session_state.qa_top_k,
                        st.session_state.qa_chat_history
                    )
                # 加载目标会话
                st.session_state.qa_current_session_id = s.session_id
                st.session_state.qa_current_session_name = s.name
                try:
                    st.session_state.qa_chat_history = json.loads(s.chat_history_json or "[]")
                except:
                    st.session_state.qa_chat_history = []
                try:
                    st.session_state.qa_selected_papers = eval(s.selected_paper_ids) if s.selected_paper_ids else []
                except:
                    st.session_state.qa_selected_papers = []
                st.session_state.qa_top_k = s.top_k or config.TOP_K_RETRIEVAL
                st.rerun()

            # 操作按钮行
            col_op1, col_op2, col_op3 = st.columns(3)
            with col_op1:
                if st.button("✏️", key=f"rename_{s.session_id}", use_container_width=True, help="重命名"):
                    st.session_state.qa_rename_target = s.session_id
                    st.rerun()
            with col_op2:
                if st.button("🗑️", key=f"del_{s.session_id}", use_container_width=True, help="删除"):
                    st.session_state.qa_confirm_delete = s.session_id
                    st.rerun()
            with col_op3:
                if st.button("🗂️", key=f"clear_{s.session_id}", use_container_width=True, help="清空对话"):
                    update_qa_session(SessionLocal(), s.session_id, {"chat_history_json": "[]"})
                    SessionLocal().close()
                    if s.session_id == st.session_state.qa_current_session_id:
                        st.session_state.qa_chat_history = []
                    st.rerun()

            # 重命名输入框
            if st.session_state.qa_rename_target == s.session_id:
                new_name = st.text_input("新名称", value=s.name, key=f"rename_input_{s.session_id}", label_visibility="collapsed")
                col_ok, col_cancel = st.columns(2)
                with col_ok:
                    if st.button("✓", key=f"rename_ok_{s.session_id}", use_container_width=True):
                        if new_name.strip():
                            db = SessionLocal()
                            update_qa_session(db, s.session_id, {"name": new_name.strip()})
                            db.close()
                            if s.session_id == st.session_state.qa_current_session_id:
                                st.session_state.qa_current_session_name = new_name.strip()
                            st.session_state.qa_rename_target = None
                            st.rerun()
                with col_cancel:
                    if st.button("✗", key=f"rename_cancel_{s.session_id}", use_container_width=True):
                        st.session_state.qa_rename_target = None
                        st.rerun()

            # 删除确认
            if st.session_state.qa_confirm_delete == s.session_id:
                st.html(f"""
                <div style="background-color: #fef2f2; border: 1px solid #fecaca; padding: 8px 10px; border-radius: 6px; margin-top: 4px;">
                    <div style="font-size: 11px; color: #991b1b; margin-bottom: 4px;">确认删除「{s.name}」？</div>
                </div>
                """)
                col_yes, col_no = st.columns(2)
                with col_yes:
                    if st.button("确认", key=f"del_yes_{s.session_id}", use_container_width=True, type="primary"):
                        delete_session_from_db(s.session_id)
                        if s.session_id == st.session_state.qa_current_session_id:
                            st.session_state.qa_current_session_id = None
                            st.session_state.qa_current_session_name = "新会话"
                            st.session_state.qa_chat_history = []
                            st.session_state.qa_selected_papers = []
                        st.session_state.qa_confirm_delete = None
                        st.rerun()
                with col_no:
                    if st.button("取消", key=f"del_no_{s.session_id}", use_container_width=True):
                        st.session_state.qa_confirm_delete = None
                        st.rerun()

        st.html("</div>")
    else:
        st.html("""
        <div style="text-align: center; padding: 20px; color: #94a3b8;">
            <div style="font-size: 24px; margin-bottom: 8px;">📭</div>
            <div style="font-size: 12px;">暂无历史会话</div>
        </div>
        """)

# ────────────────────────────────────────────
# 右侧：聊天区域
# ────────────────────────────────────────────
with col_chat:
    # 会话头部
    session_name = st.session_state.qa_current_session_name
    session_id_short = (st.session_state.qa_current_session_id or "")[:8]
    msg_count = len(st.session_state.qa_chat_history)

    st.html(f"""
    <div style="background: linear-gradient(135deg, #6366f1 0%, #4f46e5 100%); padding: 14px 20px; border-radius: 12px 12px 0 0; color: white; display: flex; justify-content: space-between; align-items: center;">
        <div style="display: flex; align-items: center; gap: 12px;">
            <span style="font-size: 18px;">💬</span>
            <div>
                <div style="font-size: 15px; font-weight: 600;">{session_name}</div>
                <div style="font-size: 11px; opacity: 0.8;">{msg_count} 轮对话 · 会话 {session_id_short}</div>
            </div>
        </div>
        <div style="display: flex; align-items: center; gap: 12px;">
            <span style="font-size: 12px; opacity: 0.8;">已选 {len(st.session_state.qa_selected_papers)} 篇论文</span>
            <span style="font-size: 12px; opacity: 0.8;">Top-K: {st.session_state.qa_top_k}</span>
        </div>
    </div>
    """)

    # ── 检索范围与参数（可折叠） ──
    with st.expander("⚙️ 检索范围与参数设置", expanded=st.session_state.qa_show_params):
        col_param1, col_param2 = st.columns([1, 1])
        with col_param1:
            st.session_state.qa_top_k = st.slider(
                "Top-K 检索数量", 1, 20, st.session_state.qa_top_k, 1,
                help="每次检索返回的文本块数量，越大检索越全面但可能引入噪声"
            )
        with col_param2:
            scope_mode = st.radio(
                "检索范围", ["全部论文", "已选论文"],
                index=1 if st.session_state.qa_selected_papers else 0,
                horizontal=True,
                help="选择在全部论文还是指定论文中检索"
            )

        if all_papers:
            st.caption(f"📚 共 {len(all_papers)} 篇论文可用")
            # 全选/取消全选
            col_all, col_none = st.columns(2)
            with col_all:
                if st.button("✅ 全选", use_container_width=True, key="qa_select_all"):
                    st.session_state.qa_selected_papers = [str(p.id) for p in all_papers]
                    st.rerun()
            with col_none:
                if st.button("❌ 取消全选", use_container_width=True, key="qa_deselect_all"):
                    st.session_state.qa_selected_papers = []
                    st.rerun()

            # 论文选择checkbox
            st.caption("点击选择论文范围：")
            paper_cols = st.columns(2)
            for i, paper in enumerate(all_papers):
                with paper_cols[i % 2]:
                    is_sel = str(paper.id) in st.session_state.qa_selected_papers
                    label = paper.title[:45] + ("..." if len(paper.title) > 45 else "")
                    if st.checkbox(label, value=is_sel, key=f"qa_paper_{paper.id}"):
                        if str(paper.id) not in st.session_state.qa_selected_papers:
                            st.session_state.qa_selected_papers.append(str(paper.id))
                    else:
                        if str(paper.id) in st.session_state.qa_selected_papers:
                            st.session_state.qa_selected_papers.remove(str(paper.id))
        else:
            render_info_box("暂无论文", "请先上传论文到知识库，然后即可开始问答。", "warning")

        # 保存参数按钮
        if st.button("💾 保存当前参数", use_container_width=True, key="save_params_btn"):
            if st.session_state.qa_current_session_id:
                save_session_to_db(
                    st.session_state.qa_current_session_id,
                    st.session_state.qa_current_session_name,
                    st.session_state.qa_selected_papers,
                    st.session_state.qa_top_k,
                    st.session_state.qa_chat_history
                )
                st.success("参数已保存")
            else:
                st.warning("请先创建会话")

    # ── 聊天消息区域 ──
    chat_container = st.container(height=480)

    with chat_container:
        if not st.session_state.qa_chat_history:
            if not all_papers:
                render_empty_state(
                    "📭", "知识库为空",
                    "请先前往「论文上传与阅读」页面上传论文到知识库，然后即可开始问答。"
                )
            else:
                st.html("""
                <div style="text-align: center; padding: 60px 20px;">
                    <div style="font-size: 56px; margin-bottom: 16px;">💬</div>
                    <div style="font-size: 18px; font-weight: 600; color: #1e293b; margin-bottom: 8px;">开始您的对话</div>
                    <div style="font-size: 13px; color: #94a3b8; line-height: 1.8;">
                        在下方输入框中输入问题，系统将基于论文知识库为您提供答案。<br>
                        所有回答均有论文引用和证据来源，可展开查看。
                    </div>
                </div>
                """)
        else:
            for idx, message in enumerate(st.session_state.qa_chat_history):
                if message["role"] == "user":
                    st.html(f"""
                    <div style="display: flex; justify-content: flex-end; margin-bottom: 16px; animation: fadeIn 0.3s ease;">
                        <div style="max-width: 75%;">
                            <div style="background: linear-gradient(135deg, #6366f1 0%, #4f46e5 100%); color: white; padding: 12px 18px; border-radius: 16px 16px 4px 16px; font-size: 14px; line-height: 1.6; box-shadow: 0 2px 8px rgba(99,102,241,0.2);">
                                {message["content"]}
                            </div>
                            <div style="font-size: 11px; color: #94a3b8; margin-top: 4px; text-align: right;">👤 #{idx + 1}</div>
                        </div>
                        <div style="width: 32px; height: 32px; background-color: #e2e8f0; border-radius: 50%; display: flex; align-items: center; justify-content: center; margin-left: 10px; flex-shrink: 0;">👤</div>
                    </div>
                    """)
                else:
                    conf = message.get("confidence", "中")
                    conf_color = {"高": "#10b981", "中": "#f59e0b", "低": "#ef4444"}.get(conf, "#64748b")
                    no_evidence = message.get("has_enough_evidence") is False

                    # 构建证据来源
                    sources = message.get("sources", [])
                    sources_html = ""
                    if sources:
                        sources_html = '<div style="margin-top: 12px; padding-top: 12px; border-top: 1px solid #e2e8f0;">'
                        sources_html += '<div style="font-size: 12px; font-weight: 600; color: #64748b; margin-bottom: 8px;">📚 证据来源（点击展开）</div>'
                        for s_idx, s in enumerate(sources):
                            title = s.get("paper_title", "未知论文")
                            page = s.get("page_number", 0)
                            score = s.get("score", 0)
                            snippet = s.get("text_snippet", "")
                            file_name = s.get("file_name", "")
                            section = s.get("section_name", "")
                            verified = s.get("verified", True)

                            score_color = "#10b981" if score >= 0.7 else ("#f59e0b" if score >= 0.4 else "#ef4444")
                            score_level = "高相关" if score >= 0.7 else ("中相关" if score >= 0.4 else "低相关")

                            sources_html += f"""
                            <details style="margin-bottom: 8px;">
                                <summary style="cursor: pointer; padding: 8px 12px; background-color: #f8fafc; border: 1px solid #e2e8f0; border-radius: 6px; font-size: 12px; color: #1e293b; display: flex; align-items: center; gap: 8px;">
                                    <span style="background-color: #6366f1; color: white; padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 600;">[{s_idx + 1}]</span>
                                    <span style="flex: 1; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">{title}</span>
                                    <span style="font-size: 11px; color: {score_color}; font-weight: 600;">{score:.2f}</span>
                                    <span style="font-size: 10px; color: {'#10b981' if verified else '#ef4444'};">{'✓' if verified else '?'}</span>
                                </summary>
                                <div style="padding: 10px 12px; border: 1px solid #e2e8f0; border-top: none; border-radius: 0 0 6px 6px; font-size: 12px; color: #475569; line-height: 1.6;">
                                    <div style="margin-bottom: 6px;"><strong>论文：</strong>{title}</div>
                                    {f'<div style="margin-bottom: 6px;"><strong>文件：</strong>{file_name}</div>' if file_name else ''}
                                    <div style="margin-bottom: 6px;"><strong>页码：</strong>第 {page} 页{f' · {section}' if section else ''}</div>
                                    <div style="margin-bottom: 6px;"><strong>检索得分：</strong><span style="color: {score_color}; font-weight: 600;">{score:.4f} ({score_level})</span></div>
                                    <div style="margin-bottom: 6px;"><strong>核验结果：</strong><span style="color: {'#10b981' if verified else '#ef4444'};">{'✅ 证据匹配' if verified else '⚠️ 需人工核验'}</span></div>
                                    <div style="background-color: #f8fafc; padding: 8px 10px; border-radius: 4px; border-left: 3px solid #6366f1; font-style: italic; margin-top: 6px;">"{snippet[:300]}{'...' if len(snippet) > 300 else ''}"</div>
                                </div>
                            </details>
                            """
                        sources_html += '</div>'
                    elif no_evidence:
                        sources_html = """
                        <div style="margin-top: 12px; padding: 10px 14px; background-color: #fffbeb; border: 1px solid #fde68a; border-radius: 8px; display: flex; align-items: flex-start; gap: 8px;">
                            <span style="font-size: 16px; flex-shrink: 0;">⚠️</span>
                            <div>
                                <div style="font-size: 12px; font-weight: 600; color: #92400e;">证据不足</div>
                                <div style="font-size: 11px; color: #a16207;">当前论文知识库中未检索到足够证据，无法给出可靠回答</div>
                            </div>
                        </div>
                        """

                    # 复制按钮
                    answer_escaped = message["content"].replace('"', '&quot;').replace('\n', '\\n').replace("'", "\\'")

                    st.html(f"""
                    <div style="display: flex; justify-content: flex-start; margin-bottom: 16px; animation: fadeIn 0.3s ease;">
                        <div style="width: 32px; height: 32px; background: linear-gradient(135deg, #6366f1, #4f46e5); border-radius: 50%; display: flex; align-items: center; justify-content: center; color: white; font-size: 14px; margin-right: 10px; flex-shrink: 0;">🤖</div>
                        <div style="max-width: 85%; flex: 1;">
                            <div style="background-color: #ffffff; border: 1px solid #e2e8f0; padding: 14px 18px; border-radius: 4px 16px 16px 16px; font-size: 14px; color: #334155; line-height: 1.7; box-shadow: 0 1px 3px rgba(0,0,0,0.06);">
                                {message["content"]}
                            </div>
                            <div style="display: flex; align-items: center; gap: 12px; margin-top: 6px; flex-wrap: wrap;">
                                <span style="font-size: 11px; color: {conf_color}; display: flex; align-items: center; gap: 4px;">
                                    {'🟢' if conf == '高' else ('🟡' if conf == '中' else '🔴')} 可信度: {conf}
                                </span>
                                <span style="font-size: 11px; color: #94a3b8;">#{idx + 1}</span>
                                <button onclick="navigator.clipboard.writeText('{answer_escaped}')" style="background: none; border: 1px solid #e2e8f0; border-radius: 4px; padding: 2px 8px; font-size: 11px; color: #64748b; cursor: pointer;">
                                    📋 复制
                                </button>
                            </div>
                            {sources_html}
                        </div>
                    </div>
                    """)

        # 思考中指示器
        if st.session_state.qa_thinking:
            st.html("""
            <div style="display: flex; justify-content: flex-start; margin-bottom: 16px;">
                <div style="width: 32px; height: 32px; background: linear-gradient(135deg, #6366f1, #4f46e5); border-radius: 50%; display: flex; align-items: center; justify-content: center; color: white; font-size: 14px; margin-right: 10px; flex-shrink: 0;">🤖</div>
                <div style="display: flex; align-items: center; gap: 6px; padding: 12px 18px; background-color: #ffffff; border: 1px solid #e2e8f0; border-radius: 4px 16px 16px 16px;">
                    <div style="width: 6px; height: 6px; background-color: #94a3b8; border-radius: 50%; animation: typing 1.4s infinite ease-in-out;"></div>
                    <div style="width: 6px; height: 6px; background-color: #94a3b8; border-radius: 50%; animation: typing 1.4s infinite ease-in-out; animation-delay: 0.2s;"></div>
                    <div style="width: 6px; height: 6px; background-color: #94a3b8; border-radius: 50%; animation: typing 1.4s infinite ease-in-out; animation-delay: 0.4s;"></div>
                    <span style="font-size: 12px; color: #94a3b8; margin-left: 6px;">正在检索并生成回答...</span>
                </div>
            </div>
            <style>
            @keyframes typing { 0%, 80%, 100% { transform: scale(0.6); opacity: 0.5; } 40% { transform: scale(1); opacity: 1; } }
            </style>
            """)

    # ── 快捷问题 ──
    st.caption("💡 快捷提问：")
    shortcuts = [
        "这篇论文的核心贡献是什么？",
        "论文使用了什么研究方法？",
        "论文的主要实验结论是什么？",
        "该领域有哪些前沿研究方向？",
        "总结一下论文的主要内容",
    ]
    sc_cols = st.columns(len(shortcuts))
    for i, (col, q) in enumerate(zip(sc_cols, shortcuts)):
        with col:
            if st.button(q, key=f"shortcut_{i}", use_container_width=True, help=f"快速提问: {q}"):
                st.session_state.qa_chat_history.append({"role": "user", "content": q})
                st.session_state.qa_thinking = True
                st.rerun()

    # ── 底部输入区域 ──
    st.markdown("---")
    col_input, col_actions = st.columns([5, 0.8])
    with col_input:
        user_input = st.chat_input(
            placeholder="输入您的问题，例如：这篇论文使用了什么检索策略？"
        )
    with col_actions:
        with st.popover("⚙️ 更多"):
            if st.button("🗑️ 清空对话", use_container_width=True, key="qa_clear_chat"):
                st.session_state.qa_chat_history = []
                if st.session_state.qa_current_session_id:
                    save_session_to_db(
                        st.session_state.qa_current_session_id,
                        st.session_state.qa_current_session_name,
                        st.session_state.qa_selected_papers,
                        st.session_state.qa_top_k,
                        []
                    )
                st.rerun()
            if st.button("📥 导出 Markdown", use_container_width=True, key="qa_export_md"):
                md = "# 论文知识库问答记录\n\n"
                md += f"**会话名称**: {st.session_state.qa_current_session_name}\n"
                md += f"**导出时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
                md += f"**检索范围**: {len(st.session_state.qa_selected_papers)} 篇论文\n"
                md += f"**Top-K**: {st.session_state.qa_top_k}\n\n---\n\n"
                for i, msg in enumerate(st.session_state.qa_chat_history, 1):
                    role = "👤 用户" if msg["role"] == "user" else "🤖 助手"
                    md += f"## {i}. {role}\n\n{msg['content']}\n\n"
                    if msg.get("sources"):
                        md += "### 证据来源\n\n"
                        for j, s in enumerate(msg["sources"], 1):
                            md += f"**[{j}] {s.get('paper_title', '')}**\n"
                            md += f"- 页码: 第{s.get('page_number', 0)}页\n"
                            md += f"- 检索得分: {s.get('score', 0):.4f}\n"
                            md += f"- 证据片段: {s.get('text_snippet', '')[:200]}\n\n"
                    md += "---\n\n"
                st.download_button("下载 Markdown", md, f"qa_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md", key="qa_dl_md")

    # ── 发送消息处理 ──
    if user_input and user_input.strip() and not st.session_state.qa_thinking:
        st.session_state.qa_chat_history.append({"role": "user", "content": user_input.strip()})
        st.session_state.qa_thinking = True
        st.rerun()

# ============================================================
# 处理思考中状态 -> 提交后台任务 -> 获取回答
# ============================================================
if st.session_state.qa_thinking:
    last_user_msg = None
    for msg in reversed(st.session_state.qa_chat_history):
        if msg["role"] == "user":
            last_user_msg = msg["content"]
            break

    if last_user_msg:
        selected_ids = [int(pid) for pid in st.session_state.qa_selected_papers] if st.session_state.qa_selected_papers else []

        task_id = task_manager.submit_task(
            task_type="knowledge_qa",
            func=process_knowledge_qa,
            user_query=last_user_msg,
            selected_paper_ids=selected_ids,
            top_k=st.session_state.qa_top_k
        )

        st.session_state.qa_running_tasks.append({
            "task_id": task_id,
            "query": last_user_msg,
            "submitted_at": time.time()
        })

    st.session_state.qa_thinking = False
    st.rerun()


# ============================================================
# 后台任务进度轮询
# ============================================================
@st.fragment(run_every="3s")
def poll_qa_tasks():
    if not st.session_state.get("qa_running_tasks"):
        return

    updated_tasks = []
    completed_tasks = []

    for task_info in st.session_state.qa_running_tasks:
        task_id = task_info["task_id"]
        status = task_manager.get_task_status(task_id)

        if status and status["status"] in ("success", "failed"):
            completed_tasks.append((task_info, status))
        else:
            updated_tasks.append(task_info)

    st.session_state.qa_running_tasks = updated_tasks

    for task_info, status in completed_tasks:
        result = status.get("result", {})

        if result.get("status") == "success":
            st.session_state.qa_chat_history.append({
                "role": "assistant",
                "content": result.get("answer", "抱歉，无法回答这个问题"),
                "sources": result.get("sources", []),
                "confidence": result.get("confidence", "中"),
                "has_enough_evidence": result.get("has_enough_evidence", True)
            })

            if st.session_state.qa_current_session_id:
                save_session_to_db(
                    st.session_state.qa_current_session_id,
                    st.session_state.qa_current_session_name,
                    st.session_state.qa_selected_papers,
                    st.session_state.qa_top_k,
                    st.session_state.qa_chat_history
                )
        else:
            st.session_state.qa_chat_history.append({
                "role": "assistant",
                "content": result.get("answer", f"抱歉，问答过程出现错误: {result.get('error', '未知错误')}"),
                "sources": [],
                "confidence": "低",
                "has_enough_evidence": False
            })

    if completed_tasks:
        st.rerun()


poll_qa_tasks()