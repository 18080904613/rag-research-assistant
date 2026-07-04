import streamlit as st
import json
import uuid
import time
from datetime import datetime
from database.session import SessionLocal
from database.crud import get_all_papers, get_paper_summary, create_research_idea
from services.research_idea_processing import process_research_idea
from services.task_manager import task_manager
from common.navigation import render_sidebar
from common.ui_components import (
    load_custom_css, render_page_header, render_empty_state, render_info_box, render_page_guide
)

st.set_page_config(page_title="科研思路与实验设计", layout="wide")
load_custom_css()
render_sidebar()

render_page_header(
    "💡 科研思路与实验设计",
    "基于多篇论文分析生成研究思路和实验方案，辅助您发现研究空白和创新方向"
)

render_page_guide(
    "操作指南",
    [
        "在左侧选择至少一篇论文作为参考，然后在下方输入您的研究方向或问题",
        "点击「生成科研思路」按钮，系统将依次执行论文阅读、对比分析、思路生成、实验设计和结果验证",
        "生成后可查看各候选创新点与实验方案，并支持保存到数据库或导出为Markdown文件",
    ]
)

# --- session_state 初始化 ---
if "idea_papers" not in st.session_state:
    st.session_state.idea_papers = []
if "idea_chat_history" not in st.session_state:
    st.session_state.idea_chat_history = []
if "idea_results" not in st.session_state:
    st.session_state.idea_results = None
if "idea_loading" not in st.session_state:
    st.session_state.idea_loading = False
if "idea_error" not in st.session_state:
    st.session_state.idea_error = None
if "idea_saved" not in st.session_state:
    st.session_state.idea_saved = False
if "idea_workflow_steps" not in st.session_state:
    st.session_state.idea_workflow_steps = []
if "idea_task_id" not in st.session_state:
    st.session_state.idea_task_id = None

# 加载论文列表
db = SessionLocal()
try:
    papers = get_all_papers(db)

    if not papers:
        render_empty_state("📚", "暂无论文", "请先上传论文后再使用科研思路生成功能。")
    else:
        col_left, col_right = st.columns([1, 3])

        # ============ 左侧：选择论文 ============
        with col_left:
            st.html("""
            <div style="background-color: #ffffff; padding: 20px; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1); margin-bottom: 16px;">
                <div style="font-size: 14px; font-weight: 600; color: #1e293b; margin-bottom: 12px;">📚 选择参考论文</div>
                <div style="font-size: 12px; color: #64748b;">
                    选择论文作为研究参考，系统将基于这些论文生成科研思路
                </div>
            </div>
            """)

            for paper in papers:
                is_selected = str(paper.id) in st.session_state.idea_papers
                checkbox_key = f"idea_paper_{paper.id}"
                if st.checkbox(
                    paper.title[:50] + ("..." if len(paper.title) > 50 else ""),
                    value=is_selected,
                    key=checkbox_key
                ):
                    if str(paper.id) not in st.session_state.idea_papers:
                        st.session_state.idea_papers.append(str(paper.id))
                else:
                    if str(paper.id) in st.session_state.idea_papers:
                        st.session_state.idea_papers.remove(str(paper.id))

            # 已选论文详情
            if st.session_state.idea_papers:
                st.html(f"""
                <div style="background-color: #f0fdf4; border: 1px solid #bbf7d0; padding: 12px; border-radius: 8px; margin-top: 12px;">
                    <div style="font-size: 13px; font-weight: 500; color: #166534;">已选择 {len(st.session_state.idea_papers)} 篇论文</div>
                </div>
                """)

                for pid_str in st.session_state.idea_papers:
                    pid = int(pid_str)
                    paper_obj = next((p for p in papers if p.id == pid), None)
                    if paper_obj:
                        date_str = paper_obj.submitted_date.strftime('%Y-%m-%d') if paper_obj.submitted_date else '未知'
                        source_label = paper_obj.source or '未知'
                        summary = get_paper_summary(db, pid)
                        has_summary = summary is not None and summary.summary_data is not None

                        st.html(f"""
                        <div style="background-color: #ffffff; border: 1px solid #e2e8f0; border-radius: 8px; padding: 12px; margin-bottom: 8px;">
                            <div style="font-size: 13px; font-weight: 600; color: #1e293b; line-height: 1.4;">
                                {paper_obj.title[:60]}{'...' if len(paper_obj.title) > 60 else ''}
                            </div>
                            <div style="font-size: 12px; color: #64748b; margin-top: 4px;">
                                {paper_obj.authors[:40] if paper_obj.authors else '未知作者'}
                            </div>
                            <div style="display: flex; gap: 8px; margin-top: 6px; flex-wrap: wrap;">
                                <span style="font-size: 11px; color: #94a3b8;">📅 {date_str}</span>
                                <span style="font-size: 11px; color: #94a3b8;">📂 {source_label}</span>
                                <span style="font-size: 11px; color: {'#10b981' if has_summary else '#ef4444'};">
                                    {'📝 已总结' if has_summary else '⚠ 未总结'}
                                </span>
                            </div>
                        </div>
                        """)
            else:
                render_info_box("选择提示", "请选择至少一篇论文作为参考", "info")

            col_clear1, col_clear2 = st.columns(2)
            with col_clear1:
                if st.button("清空选择", use_container_width=True, key="clear_paper_select"):
                    st.session_state.idea_papers = []
                    st.rerun()
            with col_clear2:
                if st.button("清空结果", use_container_width=True, key="clear_idea_results"):
                    st.session_state.idea_results = None
                    st.session_state.idea_chat_history = []
                    st.session_state.idea_error = None
                    st.session_state.idea_saved = False
                    st.rerun()

        # ============ 右侧：对话与结果 ============
        with col_right:
            # 输入区域和操作按钮
            st.html("""
            <div style="background-color: #ffffff; padding: 20px; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1); margin-bottom: 16px;">
                <div style="font-size: 14px; font-weight: 600; color: #1e293b; margin-bottom: 8px;">🎯 输入研究方向</div>
            </div>
            """)

            user_query = st.text_area(
                "研究方向",
                placeholder="例如：如何改进RAG系统的检索准确性？多跳RAG的推理链如何优化？\n提出新的检索增强方法，提升多跳问答的准确率",
                key="idea_query_input",
                label_visibility="collapsed",
                height=80
            )

            col_gen, col_clear_res = st.columns([2, 1])
            with col_gen:
                gen_disabled = not st.session_state.idea_papers or st.session_state.idea_loading
                help_text = ""
                if not st.session_state.idea_papers:
                    help_text = "请至少选择一篇论文"
                elif st.session_state.idea_loading:
                    help_text = "正在生成中，请稍候..."
                if st.button(
                    "🚀 生成科研思路", type="primary", use_container_width=True,
                    disabled=gen_disabled, help=help_text
                ):
                    query = user_query.strip() if user_query.strip() else "请基于选中的论文生成研究思路"
                    st.session_state.idea_chat_history.append({"role": "user", "content": query})
                    st.session_state.idea_loading = True
                    st.session_state.idea_error = None
                    st.session_state.idea_saved = False
                    st.rerun()
            with col_clear_res:
                if st.button("🗑 清空结果", use_container_width=True, key="clear_result_bottom"):
                    st.session_state.idea_results = None
                    st.session_state.idea_chat_history = []
                    st.session_state.idea_error = None
                    st.session_state.idea_saved = False
                    st.rerun()

            # 执行工作流（后台任务）
            if st.session_state.idea_loading:
                user_query = st.session_state.idea_chat_history[-1]["content"] if st.session_state.idea_chat_history else ""
                selected_ids = [int(pid) for pid in st.session_state.idea_papers]

                task_id = task_manager.submit_task(
                    task_type="research_idea",
                    func=process_research_idea,
                    user_query=user_query,
                    selected_paper_ids=selected_ids
                )

                st.session_state.idea_task_id = task_id
                st.session_state.idea_loading = False
                st.rerun()

            # 显示错误信息
            if st.session_state.idea_error:
                render_info_box("生成失败", st.session_state.idea_error, "error")
                if st.button("🔄 重试", key="retry_idea"):
                    st.session_state.idea_error = None
                    st.session_state.idea_loading = True
                    st.rerun()

            # 显示对话历史
            if st.session_state.idea_chat_history:
                for msg in st.session_state.idea_chat_history:
                    if msg["role"] == "user":
                        st.html(f"""
                        <div style="display: flex; justify-content: flex-end; margin-bottom: 16px;">
                            <div style="max-width: 75%;">
                                <div style="background: linear-gradient(135deg, #6366f1, #4f46e5); color: white; padding: 12px 18px; border-radius: 16px 16px 4px 16px; font-size: 14px; line-height: 1.6;">
                                    {msg["content"]}
                                </div>
                                <div style="font-size: 11px; color: #94a3b8; margin-top: 4px; text-align: right;">👤 研究方向</div>
                            </div>
                            <div style="width: 32px; height: 32px; background-color: #e2e8f0; border-radius: 50%; display: flex; align-items: center; justify-content: center; margin-left: 10px; flex-shrink: 0;">👤</div>
                        </div>
                        """)
                    else:
                        st.html(f"""
                        <div style="display: flex; justify-content: flex-start; margin-bottom: 16px;">
                            <div style="width: 32px; height: 32px; background: linear-gradient(135deg, #6366f1, #4f46e5); border-radius: 50%; display: flex; align-items: center; justify-content: center; color: white; font-size: 14px; margin-right: 10px; flex-shrink: 0;">🤖</div>
                            <div style="max-width: 85%;">
                                <div style="background-color: #ffffff; border: 1px solid #e2e8f0; padding: 14px 18px; border-radius: 4px 16px 16px 16px; font-size: 14px; color: #334155; line-height: 1.7;">
                                    {msg["content"].replace(chr(10), "<br>")}
                                </div>
                            </div>
                        </div>
                        """)

            # 显示加载状态
            if st.session_state.idea_task_id and not st.session_state.idea_results:
                st.html("""
                <div style="text-align: center; padding: 40px 20px;">
                    <div class="typing-indicator" style="margin: 0 auto;">
                        <div class="typing-dot"></div>
                        <div class="typing-dot"></div>
                        <div class="typing-dot"></div>
                    </div>
                    <div style="font-size: 13px; color: #94a3b8; margin-top: 12px;">正在后台生成科研思路，请稍候...</div>
                    <div style="font-size: 11px; color: #cbd5e1; margin-top: 4px;">您可以切换到其他页面继续操作，任务完成后会自动更新</div>
                </div>
                """)

            # 显示已有结果
            result = st.session_state.idea_results
            if result and not st.session_state.idea_loading:
                # 研究思路
                if result.get("research_ideas"):
                    st.markdown("---")
                    st.html("""
                    <div style="font-size: 16px; font-weight: 600; color: #1e293b; margin-bottom: 16px;">💡 候选创新点</div>
                    """)

                    for i, idea in enumerate(result["research_ideas"], 1):
                        priority = idea.get('priority', '中').lower()
                        priority_color = {"high": "#ef4444", "medium": "#f59e0b", "low": "#10b981"}.get(priority, "#64748b")
                        feasibility = idea.get('feasibility', '中')
                        feasibility_color = {"高": "#10b981", "中": "#f59e0b", "低": "#ef4444"}.get(feasibility, "#64748b")

                        st.html(f"""
                        <div style="background-color: #ffffff; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1); padding: 20px; margin-bottom: 16px; border-left: 4px solid {priority_color};">
                            <div style="display: flex; justify-content: space-between; align-items: flex-start; margin-bottom: 16px;">
                                <div>
                                    <div style="display: flex; align-items: center; gap: 10px;">
                                        <span style="background: linear-gradient(135deg, #6366f1, #4f46e5); color: white; padding: 4px 10px; border-radius: 4px; font-size: 13px; font-weight: 600;">#{i}</span>
                                        <h3 style="margin: 0; font-size: 16px; font-weight: 600; color: #1e293b;">{idea.get('research_problem', '未命名研究方向')}</h3>
                                    </div>
                                    <div style="display: flex; gap: 12px; margin-top: 8px;">
                                        <span style="font-size: 12px; color: {priority_color}; font-weight: 500;">
                                            ⭐ 优先级: {idea.get('priority', 'N/A')}
                                        </span>
                                        <span style="font-size: 12px; color: {feasibility_color}; font-weight: 500;">
                                            ✓ 可行性: {idea.get('feasibility', 'N/A')}
                                        </span>
                                        <span style="font-size: 12px; color: #64748b;">
                                            难度: {idea.get('implementation_difficulty', 'N/A')}
                                        </span>
                                    </div>
                                </div>
                            </div>

                            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 16px;">
                                <div style="background-color: #fef2f2; padding: 12px; border-radius: 8px; border-left: 3px solid #ef4444;">
                                    <div style="font-size: 12px; font-weight: 500; color: #991b1b; margin-bottom: 4px;">📌 现有不足</div>
                                    <div style="font-size: 13px; color: #475569;">{idea.get('existing_limitations', 'N/A')}</div>
                                </div>
                                <div style="background-color: #f0fdf4; padding: 12px; border-radius: 8px; border-left: 3px solid #10b981;">
                                    <div style="font-size: 12px; font-weight: 500; color: #166534; margin-bottom: 4px;">✨ 创新点</div>
                                    <div style="font-size: 13px; color: #1e3a8a;">{idea.get('novelty', 'N/A')}</div>
                                </div>
                            </div>

                            <div style="background-color: #eff6ff; padding: 12px; border-radius: 8px; border-left: 3px solid #3b82f6;">
                                <div style="font-size: 12px; font-weight: 500; color: #1e40af; margin-bottom: 4px;">🔧 技术方案</div>
                                <div style="font-size: 13px; color: #475569;">{idea.get('technical_solution', 'N/A')}</div>
                            </div>

                            <div style="display: flex; gap: 12px; margin-top: 12px;">
                                <span style="font-size: 11px; color: #94a3b8;">📖 证据来源: {len(idea.get('evidence_sources', []))} 篇论文</span>
                                <span style="font-size: 11px; color: #94a3b8;">⚠️ 风险: {len(idea.get('potential_risks', []))} 项</span>
                            </div>
                        </div>
                        """)

                # 实验方案
                if result.get("experiment_plan"):
                    plan = result["experiment_plan"]
                    st.markdown("---")
                    st.html("""
                    <div style="font-size: 16px; font-weight: 600; color: #1e293b; margin-bottom: 16px;">📋 实验方案</div>
                    """)

                    tabs = st.tabs(["研究设计", "数据集与Baseline", "实验流程", "评估指标"])

                    with tabs[0]:
                        st.html(f"""
                        <div style="background-color: #ffffff; padding: 20px; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1);">
                            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 16px;">
                                <div>
                                    <div style="font-size: 12px; font-weight: 500; color: #64748b; margin-bottom: 4px;">🎯 研究假设</div>
                                    <div style="font-size: 14px; color: #1e293b;">{plan.get('research_hypothesis', 'N/A')}</div>
                                </div>
                                <div>
                                    <div style="font-size: 12px; font-weight: 500; color: #64748b; margin-bottom: 4px;">📋 任务定义</div>
                                    <div style="font-size: 14px; color: #1e293b;">{plan.get('task_definition', 'N/A')}</div>
                                </div>
                            </div>
                            <div style="margin-top: 16px;">
                                <div style="font-size: 12px; font-weight: 500; color: #64748b; margin-bottom: 4px;">🧠 模型结构</div>
                                <div style="font-size: 14px; color: #475569;">{plan.get('model_structure', 'N/A')}</div>
                            </div>
                        </div>
                        """)

                    with tabs[1]:
                        st.html(f"""
                        <div style="background-color: #ffffff; padding: 20px; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1);">
                            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 16px;">
                                <div style="background-color: #f0fdf4; padding: 16px; border-radius: 8px;">
                                    <div style="font-size: 12px; font-weight: 600; color: #166534; margin-bottom: 8px;">📊 数据集</div>
                                    <div style="font-size: 14px; color: #475569;">{plan.get('datasets', 'N/A')}</div>
                                </div>
                                <div style="background-color: #fef3c7; padding: 16px; border-radius: 8px;">
                                    <div style="font-size: 12px; font-weight: 600; color: #92400e; margin-bottom: 8px;">🏗 Baseline</div>
                                    <div style="font-size: 14px; color: #475569;">{plan.get('baselines', 'N/A')}</div>
                                </div>
                            </div>
                        </div>
                        """)

                    with tabs[2]:
                        if plan.get("experiment_steps"):
                            steps_html = "".join([f"""
                            <div style="display: flex; margin-bottom: 12px;">
                                <div style="width: 28px; height: 28px; background: linear-gradient(135deg, #6366f1, #4f46e5); color: white; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 13px; font-weight: 600; margin-right: 12px; flex-shrink: 0;">{idx}</div>
                                <div style="font-size: 14px; color: #1e293b; font-weight: 500;">{step}</div>
                            </div>
                            """ for idx, step in enumerate(plan["experiment_steps"], 1)])

                            st.html(f"""
                            <div style="background-color: #ffffff; padding: 20px; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1);">
                                <div style="font-size: 14px; font-weight: 600; color: #1e293b; margin-bottom: 16px;">📝 实验步骤</div>
                                <div>{steps_html}</div>
                                <div style="margin-top: 16px; padding-top: 16px; border-top: 1px solid #e2e8f0;">
                                    <div style="font-size: 12px; font-weight: 500; color: #64748b; margin-bottom: 4px;">💻 计算资源</div>
                                    <div style="font-size: 13px; color: #475569;">{plan.get('computational_resources', 'N/A')}</div>
                                </div>
                            </div>
                            """)
                        else:
                            st.info("暂无实验步骤详情")

                    with tabs[3]:
                        st.html(f"""
                        <div style="background-color: #ffffff; padding: 20px; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1);">
                            <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 16px;">
                                <div style="background-color: #eff6ff; padding: 16px; border-radius: 8px;">
                                    <div style="font-size: 12px; font-weight: 600; color: #1e40af; margin-bottom: 8px;">🔍 检索指标</div>
                                    <div style="font-size: 14px; color: #475569;">{', '.join(plan.get('retrieval_metrics', ['N/A']))}</div>
                                </div>
                                <div style="background-color: #f0fdf4; padding: 16px; border-radius: 8px;">
                                    <div style="font-size: 12px; font-weight: 600; color: #166534; margin-bottom: 8px;">📝 生成指标</div>
                                    <div style="font-size: 14px; color: #475569;">{', '.join(plan.get('generation_metrics', ['N/A']))}</div>
                                </div>
                            </div>
                        </div>
                        """)

                # 核验结果
                if result.get("verification_result"):
                    vr = result["verification_result"]
                    st.markdown("---")
                    suggestions_html = ""
                    if vr.get("suggestions"):
                        suggestions_html = f"""
                        <div>
                            <div style="font-size: 13px; font-weight: 500; color: #64748b; margin-bottom: 8px;">💡 修改建议</div>
                            <ul style="margin: 0; padding-left: 20px;">
                                {''.join([f'<li style="font-size: 13px; color: #475569; margin-bottom: 4px;">{item}</li>' for item in vr["suggestions"]])}
                            </ul>
                        </div>
                        """

                    st.html(f"""
                    <div style="font-size: 16px; font-weight: 600; color: #1e293b; margin-bottom: 16px;">✅ 核验结果</div>
                    <div style="background-color: #f0fdf4; border: 1px solid #bbf7d0; padding: 20px; border-radius: 12px;">
                        <div style="display: flex; align-items: center; gap: 12px; margin-bottom: 16px;">
                            <div style="font-size: 32px;">✅</div>
                            <div>
                                <div style="font-size: 16px; font-weight: 600; color: #166534;">{vr.get('verification_status', 'N/A')}</div>
                                <div style="font-size: 13px; color: #15803d;">可信度: {vr.get('confidence_level', 'N/A')}</div>
                            </div>
                        </div>
                        {suggestions_html}
                    </div>
                    """)

                # 没有结果时的空状态
                if not result.get("research_ideas") and not result.get("experiment_plan"):
                    render_info_box("未生成结果", "工作流执行完成但未生成有效结果，请尝试调整研究方向或更换参考论文。", "warning")

                # 保存与导出
                if result.get("research_ideas") or result.get("experiment_plan"):
                    st.markdown("---")
                    col_save, col_export = st.columns(2)

                    with col_save:
                        if st.session_state.idea_saved:
                            st.html("""
                            <div style="display: flex; align-items: center; justify-content: center; height: 100%;">
                                <span style="background: #d1fae5; color: #065f46; padding: 8px 16px; border-radius: 20px; font-size: 13px; font-weight: 600;">✅ 已保存到数据库</span>
                            </div>
                            """)
                        else:
                            if st.button("💾 保存结果到数据库", use_container_width=True, key="save_idea_btn"):
                                try:
                                    db_save = SessionLocal()
                                    idea_data = {
                                        "research_ideas": result.get("research_ideas", []),
                                        "experiment_plan": result.get("experiment_plan", {}),
                                        "user_query": st.session_state.idea_chat_history[-1]["content"] if st.session_state.idea_chat_history else "",
                                    }
                                    create_research_idea(
                                        db_save,
                                        paper_ids=[int(pid) for pid in st.session_state.idea_papers],
                                        idea_data=idea_data,
                                        verification_result=result.get("verification_result"),
                                        workflow_task_id=result.get("workflow_task_id")
                                    )
                                    db_save.close()
                                    st.session_state.idea_saved = True
                                    st.success("结果已保存到数据库")
                                    st.rerun()
                                except Exception as e:
                                    st.error(f"保存失败: {str(e)}")

                    with col_export:
                        # 生成 Markdown 内容
                        md_lines = []
                        md_lines.append("# 科研思路与实验设计报告\n")
                        md_lines.append(f"**研究方向**: {st.session_state.idea_chat_history[-1]['content'] if st.session_state.idea_chat_history else 'N/A'}\n")
                        md_lines.append(f"**参考论文数**: {len(st.session_state.idea_papers)}\n")
                        md_lines.append(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                        md_lines.append("---\n")

                        if result.get("research_ideas"):
                            md_lines.append("## 候选创新点\n")
                            for i, idea in enumerate(result["research_ideas"], 1):
                                md_lines.append(f"### {i}. {idea.get('research_problem', '未命名')}\n")
                                md_lines.append(f"- **优先级**: {idea.get('priority', 'N/A')}\n")
                                md_lines.append(f"- **可行性**: {idea.get('feasibility', 'N/A')}\n")
                                md_lines.append(f"- **实现难度**: {idea.get('implementation_difficulty', 'N/A')}\n")
                                md_lines.append(f"- **现有不足**: {idea.get('existing_limitations', 'N/A')}\n")
                                md_lines.append(f"- **创新点**: {idea.get('novelty', 'N/A')}\n")
                                md_lines.append(f"- **技术方案**: {idea.get('technical_solution', 'N/A')}\n")
                                if idea.get('potential_risks'):
                                    md_lines.append(f"- **潜在风险**: {', '.join(idea['potential_risks'])}\n")
                                md_lines.append("\n")

                        if result.get("experiment_plan"):
                            plan = result["experiment_plan"]
                            md_lines.append("## 实验方案\n")
                            md_lines.append(f"- **研究假设**: {plan.get('research_hypothesis', 'N/A')}\n")
                            md_lines.append(f"- **任务定义**: {plan.get('task_definition', 'N/A')}\n")
                            md_lines.append(f"- **模型结构**: {plan.get('model_structure', 'N/A')}\n")
                            md_lines.append(f"- **数据集**: {plan.get('datasets', 'N/A')}\n")
                            md_lines.append(f"- **Baseline**: {plan.get('baselines', 'N/A')}\n")
                            if plan.get("experiment_steps"):
                                md_lines.append("- **实验步骤**:\n")
                                for idx, step in enumerate(plan["experiment_steps"], 1):
                                    md_lines.append(f"  {idx}. {step}\n")
                            md_lines.append(f"- **计算资源**: {plan.get('computational_resources', 'N/A')}\n")

                        if result.get("verification_result"):
                            vr = result["verification_result"]
                            md_lines.append("## 核验结果\n")
                            md_lines.append(f"- **状态**: {vr.get('verification_status', 'N/A')}\n")
                            md_lines.append(f"- **可信度**: {vr.get('confidence_level', 'N/A')}\n")
                            if vr.get("suggestions"):
                                md_lines.append("- **修改建议**:\n")
                                for s in vr["suggestions"]:
                                    md_lines.append(f"  - {s}\n")

                        md_content = "".join(md_lines)

                        st.download_button(
                            label="📥 导出为 Markdown",
                            data=md_content,
                            file_name=f"research_idea_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md",
                            mime="text/markdown",
                            use_container_width=True
                        )

finally:
    db.close()


# ============================================================
# 后台任务进度轮询
# ============================================================
@st.fragment(run_every="3s")
def poll_idea_task():
    task_id = st.session_state.get("idea_task_id")
    if not task_id or st.session_state.get("idea_results"):
        return

    status = task_manager.get_task_status(task_id)
    if status and status["status"] in ("success", "failed"):
        result = status.get("result", {})
        
        if result.get("status") == "success":
            st.session_state.idea_results = result.get("results")
            st.session_state.idea_error = None

            st.session_state.idea_chat_history.append({
                "role": "assistant",
                "content": result.get("summary", ""),
                "idea_count": result.get("idea_count", 0),
                "has_experiment": result.get("has_experiment", False),
                "confidence": result.get("confidence", "N/A")
            })
        else:
            st.session_state.idea_error = result.get("error", "生成科研思路失败")
            st.session_state.idea_results = None
            st.session_state.idea_chat_history.append({
                "role": "assistant",
                "content": result.get("summary", "抱歉，生成过程中出现错误"),
                "idea_count": 0,
                "has_experiment": False,
                "confidence": "N/A"
            })
        
        st.session_state.idea_task_id = None
        st.rerun()


poll_idea_task()