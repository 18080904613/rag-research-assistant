import streamlit as st
import json
from datetime import datetime, timedelta
from agents import recommendation_agent
from database.session import SessionLocal
from database.crud import get_recommendations, get_recommendation_feedbacks, create_recommendation_feedback, get_recommendation_count_today, get_user_interests
from database.models import RecommendationFeedback
from workflows.daily_recommendation import daily_recommendation_workflow
import uuid
from common.navigation import render_sidebar
from common.ui_components import (
    load_custom_css, stat_card, paper_card, render_page_header,
    render_empty_state, render_info_box, render_score_bar, render_page_guide, render_section_header
)

st.set_page_config(page_title="每日论文推荐", layout="wide")

load_custom_css()
render_sidebar()

render_page_header(
    "📅 每日论文推荐",
    "基于您的研究兴趣和语义相似度，智能推荐最新相关论文"
)

render_page_guide(
    "操作指南",
    [
        "在「研究兴趣设置」页面配置您的研究方向和权重",
        "点击「立即执行推荐任务」按钮，系统将自动检索并推荐最新论文",
        "浏览推荐结果，对推荐论文进行评分和反馈，帮助系统优化推荐效果",
    ]
)

# ── session_state 初始化 ──
if "daily_recs_data" not in st.session_state:
    st.session_state.daily_recs_data = None
if "daily_recs_time" not in st.session_state:
    st.session_state.daily_recs_time = None
if "daily_recs_error" not in st.session_state:
    st.session_state.daily_recs_error = None
if "daily_recs_is_running" not in st.session_state:
    st.session_state.daily_recs_is_running = False
if "daily_recs_retry_count" not in st.session_state:
    st.session_state.daily_recs_retry_count = 0

db = SessionLocal()

try:
    user_interests = get_user_interests(db)

    # 研究兴趣展示
    if user_interests:
        interests_html = "".join([f'<span class="tag tag-primary" style="padding: 6px 12px;">{interest.name} (权重: {interest.weight})</span>' for interest in user_interests])
        st.html(f"""
        <div style="background-color: #ffffff; padding: 24px; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1); margin-bottom: 24px;">
            <div style="font-size: 14px; font-weight: 600; color: #1e293b; margin-bottom: 12px;">🎯 当前研究兴趣</div>
            <div style="display: flex; flex-wrap: wrap; gap: 8px; margin-bottom: 16px;">
                {interests_html}
            </div>
        </div>
        """)
    else:
        st.html("""
        <div style="background-color: #fffbeb; border: 2px dashed #fcd34d; padding: 32px 24px; border-radius: 12px; margin-bottom: 24px; text-align: center;">
            <div style="font-size: 48px; margin-bottom: 12px;">🎯</div>
            <div style="font-size: 16px; font-weight: 600; color: #92400e; margin-bottom: 8px;">尚未设置研究兴趣</div>
            <div style="font-size: 13px; color: #a16207; margin-bottom: 16px;">请先设置研究兴趣，系统才能为您推荐相关论文</div>
            <a href="pages/03_research_interests.py" target="_self" style="display: inline-block; background-color: #f59e0b; color: white; padding: 8px 20px; border-radius: 8px; text-decoration: none; font-size: 13px; font-weight: 500;">前往设置研究兴趣 →</a>
        </div>
        """)

    # ── 操作栏：推荐按钮 + 刷新按钮 + 清除按钮 + 上次推荐时间 ──
    col_btn, col_refresh, col_clear, col_time = st.columns([1.5, 1, 1, 2])

    with col_btn:
        btn_disabled = st.session_state.daily_recs_is_running
        if st.button("🔄 立即执行推荐任务", type="primary", use_container_width=True, disabled=btn_disabled):
            st.session_state.daily_recs_is_running = True
            st.session_state.daily_recs_error = None
            st.session_state.daily_recs_retry_count = 0
            st.rerun()

    with col_refresh:
        if st.button("🔃 刷新推荐", type="secondary", use_container_width=True, disabled=st.session_state.daily_recs_is_running,
                     help="基于当前数据库中的论文刷新推荐结果"):
            st.session_state.daily_recs_is_running = True
            st.session_state.daily_recs_error = None
            st.session_state.daily_recs_retry_count = 0
            st.rerun()

    with col_clear:
        st.html("""
        <div style="background-color: #fef2f2; border: 1px solid #fecaca; padding: 10px 12px; border-radius: 8px; margin-bottom: 4px;">
            <div style="font-size: 11px; font-weight: 600; color: #dc2626; margin-bottom: 6px;">⚠️ 危险操作</div>
        """)
        if st.button("🗑️ 清除推荐结果", use_container_width=True, disabled=st.session_state.daily_recs_is_running, type="secondary"):
            st.session_state.daily_recs_data = None
            st.session_state.daily_recs_time = None
            st.session_state.daily_recs_error = None
            st.session_state.daily_recs_retry_count = 0
            st.rerun()
        st.html("</div>")

    with col_time:
        if st.session_state.daily_recs_time:
            # 计算新鲜度
            try:
                rec_time = datetime.strptime(st.session_state.daily_recs_time, "%Y-%m-%d %H:%M:%S")
                age_minutes = (datetime.now() - rec_time).total_seconds() / 60
                if age_minutes < 5:
                    freshness_badge = '<span class="tag tag-success">🟢 刚刚</span>'
                elif age_minutes < 60:
                    freshness_badge = f'<span class="tag tag-info">🔵 {int(age_minutes)}分钟前</span>'
                elif age_minutes < 1440:
                    freshness_badge = f'<span class="tag tag-warning">🟡 {int(age_minutes/60)}小时前</span>'
                else:
                    freshness_badge = f'<span class="tag tag-secondary">⚪ {int(age_minutes/1440)}天前</span>'
            except:
                freshness_badge = ""
            st.html(f"""
            <div style="background-color: #f0fdf4; border: 1px solid #bbf7d0; padding: 10px 16px; border-radius: 8px; text-align: center;">
                <span style="font-size: 12px; color: #64748b;">🕐 上次推荐</span><br>
                <span style="font-size: 14px; font-weight: 600; color: #065f46;">{st.session_state.daily_recs_time}</span>
                <div style="margin-top: 4px;">{freshness_badge}</div>
            </div>
            """)

    # ── 执行推荐工作流（带进度跟踪） ──
    if st.session_state.daily_recs_is_running:
        with st.status("正在执行推荐工作流...", expanded=True) as status:
            try:
                # 进度步骤展示
                progress_container = st.container()
                with progress_container:
                    st.html("""
                    <div style="display: flex; gap: 8px; margin-bottom: 16px;">
                        <div style="flex: 1; text-align: center;">
                            <div style="width: 32px; height: 32px; background: #6366f1; color: white; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center; font-weight: 700; font-size: 14px;">1</div>
                            <div style="font-size: 11px; color: #6366f1; margin-top: 4px; font-weight: 600;">准备任务</div>
                        </div>
                        <div style="flex: 1; display: flex; align-items: center; justify-content: center; padding-top: 0;">
                            <div style="width: 100%; height: 2px; background: #e2e8f0;"></div>
                        </div>
                        <div style="flex: 1; text-align: center;">
                            <div style="width: 32px; height: 32px; background: #e2e8f0; color: #94a3b8; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center; font-weight: 700; font-size: 14px;">2</div>
                            <div style="font-size: 11px; color: #94a3b8; margin-top: 4px; font-weight: 600;">执行工作流</div>
                        </div>
                        <div style="flex: 1; display: flex; align-items: center; justify-content: center; padding-top: 0;">
                            <div style="width: 100%; height: 2px; background: #e2e8f0;"></div>
                        </div>
                        <div style="flex: 1; text-align: center;">
                            <div style="width: 32px; height: 32px; background: #e2e8f0; color: #94a3b8; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center; font-weight: 700; font-size: 14px;">3</div>
                            <div style="font-size: 11px; color: #94a3b8; margin-top: 4px; font-weight: 600;">解析结果</div>
                        </div>
                    </div>
                    """)
                
                st.write("📋 **步骤 1/3**: 准备推荐任务参数...")
                task_id = str(uuid.uuid4())
                initial_state = {
                    "task_id": task_id,
                    "task_type": "daily_recommendation",
                    "user_query": "每日论文推荐",
                    "selected_paper_ids": [],
                    "retrieved_documents": [],
                    "paper_summaries": {},
                    "comparison_result": {},
                    "research_ideas": [],
                    "experiment_plan": {},
                    "verification_result": {},
                    "agent_logs": [],
                    "errors": [],
                    "final_answer": "",
                    "workflow_task_id": None
                }

                # 更新进度为步骤2
                st.write("🔍 **步骤 2/3**: 调用推荐工作流引擎，分析论文语义相似度...")
                progress_bar = st.progress(0, text="工作流初始化中...")
                
                for pct in [20, 50, 75, 95]:
                    progress_bar.progress(pct, text=f"工作流执行中... {pct}%")
                    # 不能真正sleep长时间，工作在invoke中完成
                
                result = daily_recommendation_workflow.invoke(initial_state)

                progress_bar.progress(100, text="工作流执行完成")

                # 更新进度为步骤3
                st.write("📊 **步骤 3/3**: 解析推荐结果，生成推荐列表...")

                if result.get("errors"):
                    err_msgs = "\n".join(result["errors"])
                    st.session_state.daily_recs_error = f"工作流部分错误: {err_msgs}"
                    st.warning(st.session_state.daily_recs_error)

                if result.get("final_answer"):
                    try:
                        recommendations = json.loads(result["final_answer"])
                        st.session_state.daily_recs_data = recommendations
                        st.session_state.daily_recs_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        st.session_state.daily_recs_error = None
                        st.session_state.daily_recs_retry_count = 0
                        status.update(label="✅ 推荐任务已完成", state="complete", expanded=False)
                    except json.JSONDecodeError:
                        st.session_state.daily_recs_data = result["final_answer"]
                        st.session_state.daily_recs_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        st.session_state.daily_recs_error = None
                        st.session_state.daily_recs_retry_count = 0
                        status.update(label="✅ 推荐任务已完成（非结构化结果）", state="complete", expanded=False)
                else:
                    st.session_state.daily_recs_error = "推荐工作流未返回有效结果"
                    status.update(label="⚠️ 推荐完成但无结果", state="error", expanded=True)

            except Exception as e:
                st.session_state.daily_recs_error = f"执行失败: {str(e)}"
                status.update(label="❌ 推荐任务失败", state="error", expanded=True)

            st.session_state.daily_recs_is_running = False
            st.rerun()

    # ── 错误提示与重试 ──
    if st.session_state.daily_recs_error and not st.session_state.daily_recs_is_running:
        retry_count = st.session_state.daily_recs_retry_count
        max_retries = 3
        col_err, col_retry = st.columns([3, 1])
        with col_err:
            error_msg = st.session_state.daily_recs_error
            if retry_count > 0:
                error_msg += f"\n\n已重试 {retry_count}/{max_retries} 次"
            render_info_box("推荐任务失败", error_msg, "error")
        with col_retry:
            if retry_count < max_retries:
                if st.button(f"🔄 重试 ({retry_count + 1}/{max_retries})", type="secondary", use_container_width=True):
                    st.session_state.daily_recs_retry_count += 1
                    st.session_state.daily_recs_error = None
                    st.rerun()
            else:
                st.html("""
                <div style="background-color: #fef2f2; padding: 8px 12px; border-radius: 8px; text-align: center; font-size: 12px; color: #dc2626;">
                    已达最大重试次数<br>请检查系统配置
                </div>
                """)
                if st.button("🔄 强制重试", type="secondary", use_container_width=True, key="force_retry"):
                    st.session_state.daily_recs_retry_count = 0
                    st.session_state.daily_recs_error = None
                    st.rerun()

    # ── 展示 session_state 中缓存的推荐结果 ──
    if st.session_state.daily_recs_data and isinstance(st.session_state.daily_recs_data, list):
        st.markdown("---")
        st.subheader("🌟 推荐结果", anchor=False)

        for i, rec in enumerate(st.session_state.daily_recs_data, 1):
            rec_data = rec.get("recommendation_data", rec)
            title = rec_data.get("title", rec.get("title", "未命名论文"))
            score = rec.get("score", 0)
            reason = rec_data.get("recommendation_reason", rec_data.get("reason", "N/A"))
            authors = rec_data.get("authors", rec.get("authors", "N/A"))
            chinese_summary = rec_data.get("chinese_summary")

            # 质量分数可视化
            quality_level = "high" if score >= 0.7 else ("medium" if score >= 0.4 else "low")
            quality_color = "#10b981" if quality_level == "high" else ("#f59e0b" if quality_level == "medium" else "#ef4444")
            quality_label = "⭐ 高质量" if quality_level == "high" else ("👍 中等" if quality_level == "medium" else "📉 较低")

            with st.expander(f"TOP {i}: {title[:80]}{'...' if len(title) > 80 else ''} | {quality_label}", expanded=(i == 1)):
                col_info, col_score = st.columns([3, 1])

                with col_info:
                    st.markdown(f"**作者**: {authors}")
                    if rec_data.get("submitted_date"):
                        st.markdown(f"**日期**: {rec_data['submitted_date']}")
                    if rec_data.get("categories"):
                        st.markdown(f"**分类**: {rec_data['categories']}")

                with col_score:
                    st.metric("推荐分数", f"{score:.2f}")
                    render_score_bar(score)
                    # 质量指示器
                    st.html(f"""
                    <div style="display: flex; align-items: center; gap: 6px; margin-top: 4px;">
                        <div style="width: 12px; height: 12px; border-radius: 50%; background-color: {quality_color};"></div>
                        <span style="font-size: 12px; color: {quality_color}; font-weight: 600;">{quality_label}</span>
                    </div>
                    """)

                if reason:
                    st.info(f"**📌 推荐理由**: {reason}")
                if chinese_summary:
                    st.markdown("**📖 中文摘要**:")
                    st.markdown(f"<div style='font-size:14px; color:#475569; line-height:1.6;'>{chinese_summary}</div>", unsafe_allow_html=True)
                if rec_data.get("key_contributions"):
                    st.markdown(f"**💡 核心贡献**: {rec_data['key_contributions']}")

                # 链接
                arxiv_url = rec_data.get("paper_url", rec.get("paper_url", ""))
                pdf_url = rec_data.get("pdf_url", rec.get("pdf_url", ""))
                if arxiv_url or pdf_url:
                    links = []
                    if arxiv_url:
                        links.append(f"[🔗 arXiv]({arxiv_url})")
                    if pdf_url:
                        links.append(f"[📄 PDF]({pdf_url})")
                    st.markdown("  ".join(links))

    elif st.session_state.daily_recs_data and isinstance(st.session_state.daily_recs_data, str):
        st.markdown("---")
        st.subheader("🌟 推荐结果", anchor=False)
        st.html(f"""
        <div style="background-color: #ffffff; padding: 24px; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1); border-left: 4px solid #6366f1;">
            <div style="font-size: 14px; font-weight: 600; color: #6366f1; margin-bottom: 12px;">📋 推荐结果（非结构化文本）</div>
            <div style="font-size: 14px; color: #334155; line-height: 1.8; white-space: pre-wrap;">{st.session_state.daily_recs_data}</div>
        </div>
        """)

    # ── 今日概览 ──
    st.markdown("---")
    rec_count = get_recommendation_count_today(db)

    # 反馈统计
    all_feedbacks = db.query(RecommendationFeedback).all()
    liked_count = sum(1 for f in all_feedbacks if f.liked)
    disliked_count = sum(1 for f in all_feedbacks if not f.liked)
    total_feedback = len(all_feedbacks)

    st.html(f"""
    <div style="display: flex; gap: 16px; margin-bottom: 8px;">
        <div style="flex: 1; background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%); padding: 24px; border-radius: 12px; box-shadow: 0 4px 12px rgba(99,102,241,0.25);">
            <div style="font-size: 13px; color: rgba(255,255,255,0.8); margin-bottom: 8px;">📅 今日推荐</div>
            <div style="font-size: 36px; font-weight: 700; color: #ffffff;">{rec_count}</div>
            <div style="font-size: 12px; color: rgba(255,255,255,0.7); margin-top: 4px;">篇论文</div>
        </div>
        <div style="flex: 1; background: linear-gradient(135deg, #10b981 0%, #059669 100%); padding: 24px; border-radius: 12px; box-shadow: 0 4px 12px rgba(16,185,129,0.25);">
            <div style="font-size: 13px; color: rgba(255,255,255,0.8); margin-bottom: 8px;">👍 正面反馈</div>
            <div style="font-size: 36px; font-weight: 700; color: #ffffff;">{liked_count}</div>
            <div style="font-size: 12px; color: rgba(255,255,255,0.7); margin-top: 4px;">有帮助</div>
        </div>
        <div style="flex: 1; background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%); padding: 24px; border-radius: 12px; box-shadow: 0 4px 12px rgba(239,68,68,0.25);">
            <div style="font-size: 13px; color: rgba(255,255,255,0.8); margin-bottom: 8px;">👎 负面反馈</div>
            <div style="font-size: 36px; font-weight: 700; color: #ffffff;">{disliked_count}</div>
            <div style="font-size: 12px; color: rgba(255,255,255,0.7); margin-top: 4px;">无帮助</div>
        </div>
        <div style="flex: 2; background-color: #ffffff; padding: 24px; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1); display: flex; align-items: center;">
            <div style="width: 100%;">
                <div style="font-size: 14px; font-weight: 600; color: #1e293b; margin-bottom: 8px;">📊 推荐状态</div>
                <div style="font-size: 13px; color: #64748b;">
                    {f"今日已为您推荐 <strong style='color:#6366f1;'>{rec_count}</strong> 篇论文，累计收到 <strong style='color:#6366f1;'>{total_feedback}</strong> 条反馈" if rec_count > 0 else "今日暂无推荐，点击上方「🔄 立即执行推荐任务」按钮开始获取个性化论文推荐"}
                </div>
                {f'<div style="margin-top: 8px; display: flex; gap: 8px; font-size: 12px; color: #64748b;"><span>👍 有帮助 {liked_count}</span><span>👎 无帮助 {disliked_count}</span></div>' if total_feedback > 0 else ''}
            </div>
        </div>
    </div>
    """)

    # ── 推荐历史 ──
    st.markdown("---")
    render_section_header("📚 推荐历史", icon="📚", subtitle="数据库中已保存的推荐论文记录")

    recommendations = get_recommendations(db, limit=20)

    if recommendations:
        # 按日期分组显示
        rec_by_date = {}
        for rec in recommendations:
            if rec.created_at:
                date_key = rec.created_at.strftime("%Y-%m-%d")
            else:
                date_key = "未知日期"
            if date_key not in rec_by_date:
                rec_by_date[date_key] = []
            rec_by_date[date_key].append(rec)

        for date_key, recs in rec_by_date.items():
            # 计算日期新鲜度标签
            today = datetime.now().date()
            try:
                rec_date = datetime.strptime(date_key, "%Y-%m-%d").date()
                days_ago = (today - rec_date).days
                if days_ago == 0:
                    date_label = "🟢 今天"
                elif days_ago == 1:
                    date_label = "🔵 昨天"
                elif days_ago < 7:
                    date_label = f"🟡 {days_ago}天前"
                else:
                    date_label = f"⚪ {date_key}"
            except:
                date_label = date_key

            # 该日期的推荐统计
            avg_score = sum(r.score for r in recs) / len(recs) if recs else 0

            st.html(f"""
            <div style="display: flex; align-items: center; gap: 12px; margin-bottom: 12px; margin-top: 16px;">
                <span style="font-size: 14px; font-weight: 600; color: #1e293b;">{date_label}</span>
                <span style="background: #e0e7ff; color: #4338ca; padding: 2px 10px; border-radius: 12px; font-size: 12px; font-weight: 600;">{len(recs)}篇</span>
                <span style="font-size: 12px; color: #94a3b8;">平均评分 {avg_score:.2f}</span>
            </div>
            """)

            for i, rec in enumerate(recs, 1):
                # 计算推荐时间与现在的差距
                if rec.created_at:
                    time_ago = datetime.now() - rec.created_at
                    if time_ago.total_seconds() < 3600:
                        time_str = f"{int(time_ago.total_seconds()/60)}分钟前"
                    elif time_ago.total_seconds() < 86400:
                        time_str = f"{int(time_ago.total_seconds()/3600)}小时前"
                    else:
                        time_str = f"{time_ago.days}天前"
                else:
                    time_str = ""

                # 质量等级
                score = rec.score or 0
                if score >= 0.7:
                    level_label = "⭐ 高质量"
                    level_color = "#10b981"
                elif score >= 0.4:
                    level_label = "👍 中等"
                    level_color = "#f59e0b"
                else:
                    level_label = "📉 较低"
                    level_color = "#ef4444"

                with st.expander(f"#{i} {rec.paper.title[:70]}{'...' if len(rec.paper.title) > 70 else ''} | {level_label} | {time_str}", expanded=False):
                    col_info, col_score = st.columns([3, 1])

                    with col_info:
                        st.write(f"**作者**: {rec.paper.authors}")
                        st.write(f"**日期**: {rec.paper.submitted_date}")
                        st.write(f"**分类**: {rec.paper.categories or '未分类'}")
                        if rec.created_at:
                            st.caption(f"🕐 推荐于 {rec.created_at.strftime('%Y-%m-%d %H:%M')}（{time_str}）")

                    with col_score:
                        st.metric("推荐分数", f"{score:.2f}")
                        st.metric("语义相似度", f"{rec.embedding_similarity:.2f}")
                        st.metric("关键词匹配", f"{rec.keyword_match_score:.2f}")
                        st.metric("新鲜度", f"{rec.freshness_score:.2f}")
                        # 综合质量条
                        st.html(f"""
                        <div style="margin-top: 8px;">
                            <div style="font-size: 11px; color: #64748b; margin-bottom: 2px;">综合评分</div>
                            <div style="height: 6px; background: #e2e8f0; border-radius: 3px; overflow: hidden;">
                                <div style="height: 100%; width: {score*100}%; background: {level_color}; border-radius: 3px;"></div>
                            </div>
                        </div>
                        """)

                    if rec.recommendation_data:
                        rec_data = rec.recommendation_data
                        if rec_data.get("reason"):
                            st.info(f"**推荐理由**: {rec_data.get('reason')}")
                        if rec_data.get("chinese_summary"):
                            st.write(f"**中文摘要**: {rec_data.get('chinese_summary')}")
                        if rec_data.get("key_contributions"):
                            st.write(f"**核心贡献**: {rec_data.get('key_contributions')}")

                    col_links, col_feedback = st.columns([1, 1])
                    with col_links:
                        arxiv_link = f"[🔗 arXiv]({rec.paper.paper_url})" if rec.paper.paper_url else ""
                        pdf_link = f"[📄 PDF]({rec.paper.pdf_url})" if rec.paper.pdf_url else ""
                        st.write(f"{arxiv_link}  {pdf_link}")

                    with col_feedback:
                        col_like, col_dislike = st.columns(2)
                        with col_like:
                            if st.button("👍 有帮助", key=f"like_{rec.id}", use_container_width=True):
                                create_recommendation_feedback(db, rec.paper_id, "有帮助")
                                render_info_box("反馈已记录", "感谢您的反馈", "success")
                                st.rerun()
                        with col_dislike:
                            if st.button("👎 无帮助", key=f"dislike_{rec.id}", use_container_width=True):
                                create_recommendation_feedback(db, rec.paper_id, "无帮助")
                                render_info_box("反馈已记录", "感谢您的反馈", "success")
                                st.rerun()
    else:
        render_empty_state("📋", "暂无推荐历史", "点击上方「立即执行推荐任务」按钮获取个性化推荐。")

finally:
    db.close()