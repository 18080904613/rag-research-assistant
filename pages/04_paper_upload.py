import streamlit as st
import os
import time
import fitz
import hashlib
import json
from database.session import SessionLocal
from database.crud import (
    get_all_papers,
    get_paper_by_file_hash,
    create_paper,
    delete_paper,
    get_paper_summary,
    create_paper_summary
)
from services.paper_processing import process_uploaded_paper
from services.task_manager import task_manager
from services.ollama_service import ollama_service
from rag.vector_store import vector_store
from rag.text_splitter import text_splitter
from rag.pdf_parser import pdf_parser
from services.config import config
from common.navigation import render_sidebar
from common.ui_components import (
    load_custom_css, stat_card, paper_card, display_progress,
    render_page_header, render_empty_state, render_info_box,
    render_page_guide
)

st.set_page_config(page_title="论文上传与阅读", layout="wide")
load_custom_css()

# ==================== 侧边栏 ====================
render_sidebar()

# ==================== 页面头部 ====================
render_page_header(
    "📤 论文上传与阅读",
    "上传PDF论文，系统将自动解析、切分、向量化并生成结构化总结"
)

render_page_guide(
    "操作指南",
    [
        "点击页面顶部区域选择本地PDF论文文件上传",
        "系统自动完成：保存文件 → PDF解析 → 文本清洗 → 切分 → 向量化 → 写入知识库 → 生成总结",
        "在「已入库论文」列表中展开论文，查看结构化总结（基本信息、研究背景、核心方法等）",
        "支持下载PDF、重新生成总结、单独或批量删除论文",
    ],
    icon="📖"
)

# ==================== 上传区域 ====================
st.html("""
<div style="background: linear-gradient(135deg, #6366f1 0%, #4f46e5 100%); padding: 32px; border-radius: 16px; color: white; margin-bottom: 24px;">
    <div style="display: flex; align-items: center; gap: 20px;">
        <div style="font-size: 56px;">📄</div>
        <div>
            <div style="font-size: 20px; font-weight: 700; margin-bottom: 8px;">上传您的论文</div>
            <div style="font-size: 14px; opacity: 0.9; line-height: 1.6;">
                支持PDF格式，系统将自动完成以下处理流程：<br>
                <span style="opacity: 0.7;">保存文件 → PDF解析 → 文本清洗 → 文本切分 → 向量化 → 写入知识库 → 生成总结 → 完成</span>
            </div>
        </div>
    </div>
</div>
""")

uploaded_files = st.file_uploader(
    "选择PDF文件上传",
    type="pdf",
    accept_multiple_files=True,
    label_visibility="visible"
)

# 初始化上传任务列表
if "upload_tasks" not in st.session_state:
    st.session_state.upload_tasks = []

# 处理新上传的文件
if uploaded_files:
    for uploaded_file in uploaded_files:
        content = uploaded_file.read()
        file_hash = hashlib.md5(content).hexdigest()

        db = SessionLocal()
        try:
            existing = get_paper_by_file_hash(db, file_hash)
            if existing:
                st.warning(f"文件 **{uploaded_file.name}** 已存在，跳过处理")
                continue
        finally:
            db.close()

        # 提交后台任务
        task_id = task_manager.submit_task(
            task_type="paper_upload",
            func=process_uploaded_paper,
            file_name=uploaded_file.name,
            file_content=content
        )

        st.session_state.upload_tasks.append({
            "task_id": task_id,
            "file_name": uploaded_file.name,
            "status": "running",
            "submitted_at": time.time()
        })

        st.success(f"📄 已提交后台任务: **{uploaded_file.name}**\n\n任务ID: `{task_id[:8]}...`\n\n您可以继续浏览其他页面，任务将在后台执行。")

# ============================================================
# 后台任务进度轮询
# ============================================================
@st.fragment(run_every="3s")
def poll_upload_tasks():
    """轮询上传任务状态"""
    if not st.session_state.get("upload_tasks"):
        return

    updated_tasks = []
    for task_info in st.session_state.upload_tasks:
        task_id = task_info["task_id"]
        status = task_manager.get_task_status(task_id)

        if status:
            task_info["status"] = status["status"]
            task_info["progress"] = status.get("progress", 0)
            task_info["progress_message"] = status.get("progress_message", "")
            task_info["result"] = status.get("result")
            task_info["error"] = status.get("error")

        updated_tasks.append(task_info)

    st.session_state.upload_tasks = updated_tasks


# 显示任务进度
poll_upload_tasks()

if st.session_state.get("upload_tasks"):
    st.markdown("---")
    st.subheader("📋 后台任务进度", anchor=False)

    for task_info in st.session_state.upload_tasks:
        task_id = task_info["task_id"]
        file_name = task_info["file_name"]
        status = task_info["status"]
        progress = task_info.get("progress", 0)
        progress_message = task_info.get("progress_message", "")

        if status == "running":
            with st.status(f"⏳ 处理中: {file_name}", expanded=True) as status_obj:
                st.progress(progress, text=f"{progress}% - {progress_message}")
                st.write("任务正在后台执行，您可以切换到其他页面继续操作。")

        elif status == "success":
            result = task_info.get("result", {})
            page_count = result.get("page_count", 0)
            chunk_count = result.get("chunk_count", 0)
            total_time = result.get("total_time", 0)

            st.html(f"""
            <div style="background-color: #f0fdf4; border: 1px solid #bbf7d0; border-radius: 16px; padding: 24px; margin-bottom: 16px;">
                <div style="display: flex; align-items: center; gap: 12px; margin-bottom: 16px;">
                    <span style="font-size: 28px;">✅</span>
                    <span style="font-size: 18px; font-weight: 700; color: #065f46;">处理完成 · {file_name}</span>
                </div>
                <div style="display: flex; gap: 24px; flex-wrap: wrap;">
                    <div style="flex: 1; min-width: 120px; background: white; border-radius: 12px; padding: 16px; text-align: center; box-shadow: 0 1px 3px rgba(0,0,0,0.06);">
                        <div style="font-size: 28px; font-weight: 700; color: #6366f1;">{page_count}</div>
                        <div style="font-size: 13px; color: #64748b; margin-top: 4px;">📄 PDF 页数</div>
                    </div>
                    <div style="flex: 1; min-width: 120px; background: white; border-radius: 12px; padding: 16px; text-align: center; box-shadow: 0 1px 3px rgba(0,0,0,0.06);">
                        <div style="font-size: 28px; font-weight: 700; color: #3b82f6;">{chunk_count}</div>
                        <div style="font-size: 13px; color: #64748b; margin-top: 4px;">🧩 文本块</div>
                    </div>
                    <div style="flex: 1; min-width: 120px; background: white; border-radius: 12px; padding: 16px; text-align: center; box-shadow: 0 1px 3px rgba(0,0,0,0.06);">
                        <div style="font-size: 28px; font-weight: 700; color: #10b981;">{total_time:.1f}s</div>
                        <div style="font-size: 13px; color: #64748b; margin-top: 4px;">⏱️ 处理耗时</div>
                    </div>
                </div>
            </div>
            """)

        elif status == "failed":
            error = task_info.get("error", "")
            st.html(f"""
            <div style="background-color: #fef2f2; border: 1px solid #fecaca; border-radius: 16px; padding: 24px; margin-bottom: 16px;">
                <div style="display: flex; align-items: center; gap: 12px; margin-bottom: 12px;">
                    <span style="font-size: 28px;">❌</span>
                    <span style="font-size: 18px; font-weight: 700; color: #991b1b;">处理失败 · {file_name}</span>
                </div>
                <div style="font-size: 14px; color: #dc2626;">{error}</div>
            </div>
            """)

        elif status == "partial":
            result = task_info.get("result", {})
            error = result.get("error", "")
            st.warning(f"⚠️ 论文已入库，但总结生成失败: {error}")

        elif status == "skipped":
            st.info(f"⏭️ 文件 **{file_name}** 已存在，已跳过")

# ==================== 已入库论文列表 ====================
st.markdown("---")
st.subheader("📚 已入库论文", anchor=False)

db = SessionLocal()
try:
    papers = get_all_papers(db)

    if papers:
        # 批量操作栏
        col_title, col_batch = st.columns([3, 1])
        with col_title:
            st.caption(f"共 {len(papers)} 篇论文")
        with col_batch:
            if st.button("🗑️ 批量删除", key="batch_delete_btn", use_container_width=True):
                st.session_state["batch_delete_mode"] = not st.session_state.get("batch_delete_mode", False)

        # 批量删除模式
        batch_mode = st.session_state.get("batch_delete_mode", False)
        if batch_mode:
            st.html("""
            <div style="background: linear-gradient(135deg, #dc2626 0%, #b91c1c 100%); padding: 20px 24px; border-radius: 12px; margin-bottom: 16px; animation: pulse-border 2s infinite;">
                <div style="display: flex; align-items: center; gap: 12px;">
                    <span style="font-size: 28px;">🗑️</span>
                    <div>
                        <div style="font-size: 16px; font-weight: 700; color: white;">批量删除模式已激活</div>
                        <div style="font-size: 13px; color: rgba(255,255,255,0.85); margin-top: 4px;">勾选下方论文旁的复选框，然后点击「确认删除」按钮执行操作</div>
                    </div>
                </div>
            </div>
            <style>
            @keyframes pulse-border {
                0%, 100% { box-shadow: 0 0 0 0 rgba(220, 38, 38, 0.4); }
                50% { box-shadow: 0 0 0 8px rgba(220, 38, 38, 0); }
            }
            </style>
            """)

            selected_papers = []
            for paper in papers:
                if st.checkbox(f"{paper.title}", key=f"batch_select_{paper.id}"):
                    selected_papers.append(paper)

            if selected_papers:
                col_confirm, col_cancel, col_count = st.columns([1, 1, 2])
                with col_confirm:
                    if st.button(f"✅ 确认删除 {len(selected_papers)} 篇论文", key="batch_confirm_delete", use_container_width=True, type="primary"):
                        with st.spinner(f"正在删除 {len(selected_papers)} 篇论文..."):
                            for paper in selected_papers:
                                try:
                                    if paper.pdf_local_path and os.path.exists(paper.pdf_local_path):
                                        os.remove(paper.pdf_local_path)
                                except Exception:
                                    pass
                                try:
                                    vector_store.delete_by_paper_id(str(paper.id))
                                except Exception:
                                    pass
                                delete_paper(db, paper.id)
                            st.session_state["batch_delete_mode"] = False
                            st.success(f"已成功删除 {len(selected_papers)} 篇论文")
                            st.rerun()
                with col_cancel:
                    if st.button("❌ 取消", key="batch_cancel", use_container_width=True):
                        st.session_state["batch_delete_mode"] = False
                        st.rerun()
            else:
                st.caption("请勾选上方论文进行批量删除")
                if st.button("❌ 退出批量删除模式", key="batch_exit", use_container_width=True):
                    st.session_state["batch_delete_mode"] = False
                    st.rerun()

            st.markdown("---")

        # 论文列表
        for paper in papers:
            with st.expander(f"📄 {paper.title}", expanded=False):
                col_meta, col_tags = st.columns([3, 1])
                with col_meta:
                    st.write(f"**作者**: {paper.authors}")
                    st.write(f"**来源**: {paper.source}")
                    st.write(f"**创建时间**: {paper.created_at.strftime('%Y-%m-%d %H:%M') if paper.created_at else '未知'}")
                    st.write(f"**最后更新**: {paper.updated_at.strftime('%Y-%m-%d %H:%M') if paper.updated_at else '未知'}")
                    if paper.abstract:
                        st.write(f"**摘要**: {paper.abstract[:300]}{'...' if len(paper.abstract) > 300 else ''}")
                with col_tags:
                    if paper.is_favorite:
                        st.html('<span class="tag tag-success">已收藏</span>')
                    if paper.is_indexed:
                        st.html('<span class="tag tag-primary">已向量化</span>')
                    # 来源标签：arXiv 和上传使用不同颜色
                    if paper.source == 'arxiv':
                        st.html('<span class="tag tag-info">📡 arXiv</span>')
                    elif paper.source == 'upload':
                        st.html('<span class="tag tag-warning">📤 上传</span>')
                    else:
                        st.html(f'<span class="tag tag-secondary">{paper.source}</span>')

                # 结构化总结
                summary = get_paper_summary(db, paper.id)
                if summary and summary.summary_data:
                    summary_data = summary.summary_data
                    tabs = st.tabs(["基本信息", "研究背景", "核心方法", "实验结果", "创新点与局限", "研究启发"])

                    with tabs[0]:
                        st.write(f"**论文标题**: {paper.title}")
                        st.write(f"**作者**: {paper.authors}")
                        st.write(f"**来源**: {paper.source}")
                        if summary_data.get("research_problem"):
                            st.write(f"**研究问题**: {summary_data.get('research_problem')}")
                        if summary_data.get("datasets"):
                            st.write(f"**数据集**: {summary_data.get('datasets')}")
                        if summary_data.get("evaluation_metrics"):
                            st.write(f"**评价指标**: {summary_data.get('evaluation_metrics')}")

                    with tabs[1]:
                        st.write(summary_data.get("research_background", "论文中未明确说明"))

                    with tabs[2]:
                        if summary_data.get("core_method"):
                            st.write("**核心方法**:")
                            st.write(summary_data["core_method"])
                        if summary_data.get("overall_framework"):
                            st.write("**整体架构**:")
                            st.write(summary_data["overall_framework"])
                        if summary_data.get("retrieval_module"):
                            st.write("**检索模块**:")
                            st.write(summary_data["retrieval_module"])
                        if summary_data.get("generation_module"):
                            st.write("**生成模块**:")
                            st.write(summary_data["generation_module"])

                    with tabs[3]:
                        if summary_data.get("experimental_results"):
                            st.write("**实验结果**:")
                            st.write(summary_data["experimental_results"])
                        if summary_data.get("ablation_studies"):
                            st.write("**消融实验**:")
                            st.write(summary_data["ablation_studies"])
                        if summary_data.get("baselines"):
                            st.write("**Baseline**:")
                            st.write(summary_data["baselines"])

                    with tabs[4]:
                        col_novel, col_limit = st.columns(2)
                        with col_novel:
                            st.write("**创新点**:")
                            st.write(summary_data.get("novelty", "论文中未明确说明"))
                        with col_limit:
                            st.write("**局限性**:")
                            st.write(summary_data.get("limitations", "论文中未明确说明"))
                        if summary_data.get("reproducibility_challenges"):
                            st.write("**复现难点**:")
                            st.write(summary_data["reproducibility_challenges"])

                    with tabs[5]:
                        if summary_data.get("research_implications"):
                            st.write("**研究启发**:")
                            st.write(summary_data["research_implications"])
                        if summary_data.get("training_method"):
                            st.write("**训练方法**:")
                            st.write(summary_data["training_method"])

                # 操作按钮
                col_download, col_resummarize, col_delete = st.columns(3)
                with col_download:
                    if paper.pdf_local_path and os.path.exists(paper.pdf_local_path):
                        with open(paper.pdf_local_path, "rb") as f:
                            st.download_button(
                                "📥 下载PDF", f,
                                file_name=os.path.basename(paper.pdf_local_path),
                                key=f"dl_{paper.id}",
                                use_container_width=True
                            )

                with col_resummarize:
                    if st.button("🔄 重新总结", key=f"resummarize_{paper.id}", use_container_width=True):
                        with st.status(f"🔄 正在重新生成总结: {paper.title}", expanded=True) as resume_status:
                            st.write("⏳ **正在调用AI模型重新生成总结...**")
                            result = paper_reader_agent.execute(paper_id=paper.id, file_path=paper.pdf_local_path)
                            if result["status"] == "success":
                                resume_status.update(
                                    label=f"✅ 总结已重新生成: {paper.title}",
                                    state="complete"
                                )
                                st.success("总结已重新生成")
                                time.sleep(0.5)
                                st.rerun()
                            else:
                                resume_status.update(
                                    label=f"❌ 重新总结失败: {paper.title}",
                                    state="error"
                                )
                                st.error(f"重新总结失败: {result.get('error', '未知错误')}")

                with col_delete:
                    confirm_key = f"confirm_delete_{paper.id}"
                    is_confirming = st.session_state.get(confirm_key, False)
                    if is_confirming:
                        col_yes, col_no = st.columns(2)
                        with col_yes:
                            if st.button("✅ 确认", key=f"del_yes_{paper.id}", use_container_width=True, type="primary"):
                                with st.spinner("正在删除..."):
                                    try:
                                        if paper.pdf_local_path and os.path.exists(paper.pdf_local_path):
                                            os.remove(paper.pdf_local_path)
                                    except Exception:
                                        pass
                                    try:
                                        vector_store.delete_by_paper_id(str(paper.id))
                                    except Exception:
                                        pass
                                    delete_paper(db, paper.id)
                                    st.session_state.pop(confirm_key, None)
                                    st.success(f"论文「{paper.title}」已删除")
                                    st.rerun()
                        with col_no:
                            if st.button("❌ 取消", key=f"del_no_{paper.id}", use_container_width=True):
                                st.session_state.pop(confirm_key, None)
                                st.rerun()
                        st.html(f"""
                        <div style="background-color: #fef2f2; border: 1px solid #fecaca; border-radius: 8px; padding: 10px 12px; margin-top: 8px;">
                            <div style="font-size: 12px; color: #991b1b;">⚠️ 此操作将同步删除PDF文件、数据库记录和向量索引，不可恢复</div>
                        </div>
                        """)
                    else:
                        if st.button("🗑️ 删除", key=f"delete_{paper.id}", use_container_width=True):
                            st.session_state[confirm_key] = True
                            st.rerun()

    else:
        render_empty_state("📚", "暂无已入库论文", "点击上方区域上传PDF文件，系统将自动解析并生成结构化总结。")

finally:
    db.close()