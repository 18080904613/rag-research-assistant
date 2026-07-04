import streamlit as st
import json
import time
from datetime import datetime
from database.session import SessionLocal
from database.crud import get_all_papers, get_paper_summary
from services.comparison_processing import process_paper_comparison
from services.task_manager import task_manager
from common.navigation import render_sidebar
from common.ui_components import (
    load_custom_css, render_page_header, render_empty_state, render_info_box, render_page_guide
)

st.set_page_config(page_title="多论文对比", layout="wide")
load_custom_css()

render_sidebar()

render_page_header(
    "🔄 多论文对比",
    "选择至少两篇已总结论文进行结构化对比分析，发现研究趋势和未解决问题"
)

render_page_guide("操作指南", [
    "在左侧选择 2-5 篇已总结的论文（未总结的论文将自动调用阅读Agent生成总结）",
    "点击「开始对比」按钮，系统将调用对比分析Agent进行多维度比较",
    "查看结构化对比结果，包括对比表格、共同点、差异、趋势和未解决问题，可导出为Markdown",
])

# --- session_state 初始化 ---
if "comparison_result" not in st.session_state:
    st.session_state.comparison_result = None
if "comparison_summaries" not in st.session_state:
    st.session_state.comparison_summaries = None
if "comparison_loading" not in st.session_state:
    st.session_state.comparison_loading = False
if "comparison_error" not in st.session_state:
    st.session_state.comparison_error = None
if "comparison_selected_ids" not in st.session_state:
    st.session_state.comparison_selected_ids = []
if "comparison_task_id" not in st.session_state:
    st.session_state.comparison_task_id = None

db = SessionLocal()
try:
    papers = get_all_papers(db)

    if not papers:
        render_empty_state("📚", "暂无论文", "请先上传论文后再进行对比分析。")
    else:
        col_select, col_result = st.columns([1, 2])

        # ============ 左侧：选择论文 ============
        with col_select:
            st.html("""
            <div style="background-color: #ffffff; padding: 20px; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1); margin-bottom: 16px;">
                <div style="font-size: 14px; font-weight: 600; color: #1e293b; margin-bottom: 8px;">📚 选择论文</div>
                <div style="font-size: 12px; color: #94a3b8;">请选择2-5篇论文进行对比分析</div>
            </div>
            """)

            selected_papers = st.multiselect(
                "选择论文",
                options=[(p.id, p.title) for p in papers],
                format_func=lambda x: x[1][:60] + ("..." if len(x[1]) > 60 else ""),
                max_selections=5,
                label_visibility="collapsed",
                key="comparison_paper_select"
            )

            paper_ids = [p[0] for p in selected_papers]
            st.session_state.comparison_selected_ids = paper_ids

            # 显示已选论文详情
            if selected_papers:
                st.html(f"""
                <div style="background-color: #f0fdf4; border: 1px solid #bbf7d0; padding: 12px; border-radius: 8px; margin-top: 12px;">
                    <div style="font-size: 13px; font-weight: 500; color: #166534;">已选择 {len(selected_papers)} 篇论文</div>
                </div>
                """)

                for pid, ptitle in selected_papers:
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

            # 操作按钮
            col_btn1, col_btn2 = st.columns(2)
            with col_btn1:
                btn_disabled = len(paper_ids) < 2 or st.session_state.comparison_loading
                help_text = ""
                if len(paper_ids) < 2:
                    help_text = "请至少选择2篇论文"
                elif st.session_state.comparison_loading:
                    help_text = "正在对比中..."
                if st.button(
                    "开始对比", type="primary", use_container_width=True,
                    disabled=btn_disabled, key="start_comparison_btn",
                    help=help_text
                ):
                    st.session_state.comparison_loading = True
                    st.session_state.comparison_error = None
                    st.rerun()
                if len(paper_ids) < 2:
                    st.caption("⚠️ 请至少选择2篇论文")

            with col_btn2:
                if st.button("清空对比", use_container_width=True, key="clear_comparison_btn"):
                    st.session_state.comparison_result = None
                    st.session_state.comparison_summaries = None
                    st.session_state.comparison_error = None
                    st.rerun()

            # 执行对比
            if st.session_state.comparison_loading and len(paper_ids) >= 2:
                papers_data = []
                for paper_id in paper_ids:
                    paper_obj = next((p for p in papers if p.id == paper_id), None)
                    if paper_obj:
                        papers_data.append({
                            "id": paper_obj.id,
                            "title": paper_obj.title,
                            "authors": paper_obj.authors or "",
                            "abstract": paper_obj.abstract or ""
                        })

                task_id = task_manager.submit_task(
                    task_type="paper_comparison",
                    func=process_paper_comparison,
                    paper_ids=paper_ids,
                    papers_data=papers_data
                )

                st.session_state.comparison_task_id = task_id
                st.session_state.comparison_loading = False
                st.rerun()

            # 显示错误信息
            if st.session_state.comparison_error:
                render_info_box("对比失败", st.session_state.comparison_error, "error")
                if st.button("🔄 重试对比", key="retry_comparison", use_container_width=True):
                    st.session_state.comparison_error = None
                    st.session_state.comparison_loading = True
                    st.rerun()

        # ============ 右侧：对比结果 ============
        with col_result:
            comparison = st.session_state.comparison_result
            summaries = st.session_state.comparison_summaries

            if st.session_state.comparison_task_id and not comparison:
                st.html("""
                <div style="text-align: center; padding: 60px 20px;">
                    <div class="typing-indicator" style="margin: 0 auto;">
                        <div class="typing-dot"></div>
                        <div class="typing-dot"></div>
                        <div class="typing-dot"></div>
                    </div>
                    <div style="font-size: 13px; color: #94a3b8; margin-top: 12px;">正在生成对比分析，请稍候...</div>
                </div>
                """)
            elif comparison and summaries:
                # 顶部：导出 + 清空按钮
                col_export, col_clear2 = st.columns([2, 1])
                with col_export:
                    md_lines = []
                    md_lines.append("# 论文对比分析\n")
                    md_lines.append(f"**对比论文**: {', '.join([s['title'] for s in summaries])}\n")
                    md_lines.append(f"**生成时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
                    if comparison.get("similarities"):
                        md_lines.append("## 共同点\n")
                        for point in comparison["similarities"]:
                            md_lines.append(f"- {point}\n")
                        md_lines.append("\n")
                    if comparison.get("differences"):
                        md_lines.append("## 关键差异\n")
                        for diff in comparison["differences"]:
                            md_lines.append(f"- {diff}\n")
                        md_lines.append("\n")
                    if comparison.get("unsolved_problems"):
                        md_lines.append("## 尚未解决的问题\n")
                        for p in comparison["unsolved_problems"]:
                            md_lines.append(f"- {p}\n")
                        md_lines.append("\n")
                    if comparison.get("trends"):
                        md_lines.append("## 发展趋势\n")
                        for t in comparison["trends"]:
                            md_lines.append(f"- {t}\n")
                        md_lines.append("\n")
                    if comparison.get("applicable_scenarios"):
                        md_lines.append("## 适用场景\n")
                        for s in comparison["applicable_scenarios"]:
                            md_lines.append(f"- {s}\n")
                        md_lines.append("\n")
                    md_content = "".join(md_lines)
                    st.download_button(
                        "📥 导出完整对比报告 (Markdown)", md_content,
                        file_name=f"comparison_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md",
                        key="dl_comparison_md", type="primary", use_container_width=True
                    )
                with col_clear2:
                    if st.button("🗑 清空结果", use_container_width=True, key="clear_result_btn"):
                        st.session_state.comparison_result = None
                        st.session_state.comparison_summaries = None
                        st.session_state.comparison_error = None
                        st.rerun()

                # 对比总览摘要
                sim_count = len(comparison.get("similarities", []))
                diff_count = len(comparison.get("differences", []))
                trend_count = len(comparison.get("trends", []))
                problem_count = len(comparison.get("unsolved_problems", []))
                paper_titles = [s['title'][:40] for s in summaries]

                summary_items_html = ""
                if sim_count > 0:
                    summary_items_html += f'<div style="display: flex; align-items: center; gap: 6px;"><span style="font-size: 20px;">🤝</span><span style="font-size: 13px; color: #166534;">发现 <b>{sim_count}</b> 个共同点</span></div>'
                if diff_count > 0:
                    summary_items_html += f'<div style="display: flex; align-items: center; gap: 6px;"><span style="font-size: 20px;">⚡</span><span style="font-size: 13px; color: #92400e;">识别 <b>{diff_count}</b> 个关键差异</span></div>'
                if trend_count > 0:
                    summary_items_html += f'<div style="display: flex; align-items: center; gap: 6px;"><span style="font-size: 20px;">📈</span><span style="font-size: 13px; color: #1e40af;">归纳 <b>{trend_count}</b> 个发展趋势</span></div>'
                if problem_count > 0:
                    summary_items_html += f'<div style="display: flex; align-items: center; gap: 6px;"><span style="font-size: 20px;">❓</span><span style="font-size: 13px; color: #991b1b;">发现 <b>{problem_count}</b> 个未解决问题</span></div>'

                st.html(f"""
                <div style="background: linear-gradient(135deg, #eff6ff 0%, #f0fdf4 100%); border: 1px solid #bfdbfe; padding: 20px; border-radius: 12px; margin-bottom: 16px;">
                    <div style="font-size: 15px; font-weight: 600; color: #1e40af; margin-bottom: 12px;">📋 对比总览</div>
                    <div style="font-size: 13px; color: #475569; margin-bottom: 12px; line-height: 1.6;">
                        共对比 <b>{len(summaries)}</b> 篇论文：{"、".join(paper_titles)}
                    </div>
                    <div style="display: flex; flex-wrap: wrap; gap: 16px;">{summary_items_html}</div>
                </div>
                """)

                # 对比表格
                if comparison.get("comparison_table"):
                    header_cols = "".join([
                        f"<th style='padding: 12px; text-align: left; font-size: 13px; font-weight: 600; color: #475569; border-bottom: 2px solid #e2e8f0;'>{s['title'][:30]}</th>"
                        for s in summaries
                    ])
                    table_rows = []
                    for row in comparison["comparison_table"]:
                        dim = row.get("dimension", "")
                        cells = "".join([
                            f"<td style='padding: 12px; font-size: 13px; color: #64748b;'>{row.get(f'paper_{j+1}', '未说明')[:80]}</td>"
                            for j in range(len(summaries))
                        ])
                        table_rows.append(f"<tr style='border-bottom: 1px solid #f1f5f9;'><td style='padding: 12px; font-size: 13px; color: #1e293b; font-weight: 500;'>{dim}</td>{cells}</tr>")

                    st.html(f"""
                    <div style="background-color: #ffffff; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1); overflow: hidden; margin-bottom: 16px;">
                        <div style="background: linear-gradient(135deg, #06b6d4 0%, #0891b2 100%); padding: 16px 20px;">
                            <div style="font-size: 15px; font-weight: 600; color: white;">核心维度对比表</div>
                        </div>
                        <div style="overflow-x: auto;">
                            <table style="width: 100%; border-collapse: collapse;">
                                <thead>
                                    <tr style="background-color: #f8fafc;">
                                        <th style="padding: 12px; text-align: left; font-size: 13px; font-weight: 600; color: #475569; border-bottom: 2px solid #e2e8f0;">维度</th>
                                        {header_cols}
                                    </tr>
                                </thead>
                                <tbody>{"".join(table_rows)}</tbody>
                            </table>
                        </div>
                    </div>
                    """)

                # 共同点
                if comparison.get("similarities"):
                    sims_html = "".join([
                        f'<span style="background-color: #f0fdf4; border: 1px solid #bbf7d0; color: #166534; padding: 6px 12px; border-radius: 20px; font-size: 13px;">{point[:80]}</span>'
                        for point in comparison["similarities"]
                    ])
                    st.html(f"""
                    <div style="background-color: #ffffff; padding: 20px; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1); margin-bottom: 16px;">
                        <div style="font-size: 14px; font-weight: 600; color: #1e293b; margin-bottom: 12px;">🤝 共同点</div>
                        <div style="display: flex; flex-wrap: wrap; gap: 8px;">{sims_html}</div>
                    </div>
                    """)

                # 差异
                if comparison.get("differences"):
                    diffs_html = "".join([
                        f'<div style="background-color: #fffbeb; border-left: 4px solid #f59e0b; padding: 12px; margin-bottom: 8px; border-radius: 0 8px 8px 0;"><div style="font-size: 13px; color: #92400e;">{diff}</div></div>'
                        for diff in comparison["differences"]
                    ])
                    st.html(f"""
                    <div style="background-color: #ffffff; padding: 20px; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1); margin-bottom: 16px;">
                        <div style="font-size: 14px; font-weight: 600; color: #1e293b; margin-bottom: 12px;">⚡ 关键差异</div>
                        {diffs_html}
                    </div>
                    """)

                # 适用场景 + 发展趋势
                has_scenarios = bool(comparison.get("applicable_scenarios"))
                has_trends = bool(comparison.get("trends"))

                if has_scenarios or has_trends:
                    col_scenarios, col_trends = st.columns(2)

                    with col_scenarios:
                        if has_scenarios:
                            sc_html = "".join([
                                f"<li style='font-size: 13px; color: #64748b; margin-bottom: 6px;'>{s}</li>"
                                for s in comparison["applicable_scenarios"]
                            ])
                            st.html(f"""
                            <div style="background-color: #ffffff; padding: 20px; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1);">
                                <div style="font-size: 14px; font-weight: 600; color: #1e293b; margin-bottom: 12px;">🎯 适用场景</div>
                                <ul style="margin: 0; padding-left: 20px;">{sc_html}</ul>
                            </div>
                            """)
                        elif has_trends:
                            # 如果只有趋势没有场景，占位
                            pass

                    with col_trends:
                        if has_trends:
                            tr_html = "".join([
                                f"<li style='font-size: 13px; color: #64748b; margin-bottom: 6px;'>{t}</li>"
                                for t in comparison["trends"]
                            ])
                            st.html(f"""
                            <div style="background-color: #ffffff; padding: 20px; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1);">
                                <div style="font-size: 14px; font-weight: 600; color: #1e293b; margin-bottom: 12px;">📈 发展趋势</div>
                                <ul style="margin: 0; padding-left: 20px;">{tr_html}</ul>
                            </div>
                            """)

                # 未解决问题
                if comparison.get("unsolved_problems"):
                    prob_html = "".join([
                        f'<div style="background-color: white; padding: 12px; border-radius: 8px;"><div style="font-size: 13px; color: #7f1d1d;">{p}</div></div>'
                        for p in comparison["unsolved_problems"]
                    ])
                    st.html(f"""
                    <div style="background-color: #fef2f2; border: 1px solid #fecaca; padding: 20px; border-radius: 12px; margin-top: 16px;">
                        <div style="font-size: 14px; font-weight: 600; color: #991b1b; margin-bottom: 12px;">❓ 尚未解决的问题</div>
                        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 12px;">{prob_html}</div>
                    </div>
                    """)

            elif not st.session_state.comparison_loading and not st.session_state.comparison_task_id:
                render_empty_state(
                    "🔄", "选择论文开始对比",
                    "请在左侧选择至少两篇论文，系统将自动生成结构化对比分析。\n\n"
                    "💡 **提示：**\n"
                    "- 选择同一领域的论文对比效果最佳\n"
                    "- 未总结的论文将自动调用阅读Agent生成总结\n"
                    "- 对比结果可导出为Markdown报告"
                )

finally:
    db.close()


# ============================================================
# 后台任务进度轮询
# ============================================================
@st.fragment(run_every="3s")
def poll_comparison_task():
    task_id = st.session_state.get("comparison_task_id")
    if not task_id or st.session_state.get("comparison_result"):
        return

    status = task_manager.get_task_status(task_id)
    if status and status["status"] in ("success", "failed"):
        result = status.get("result", {})
        
        if result.get("status") == "success":
            st.session_state.comparison_result = result.get("comparison")
            st.session_state.comparison_summaries = result.get("summaries", [])
            st.session_state.comparison_error = None
        else:
            st.session_state.comparison_error = result.get("error", "对比分析失败")
            st.session_state.comparison_result = None
            st.session_state.comparison_summaries = None
        
        st.session_state.comparison_task_id = None
        st.rerun()


poll_comparison_task()