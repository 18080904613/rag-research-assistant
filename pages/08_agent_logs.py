import streamlit as st
import json
from database.session import SessionLocal
from database.crud import get_all_tasks, get_agent_execution_logs
from datetime import datetime, timedelta
from common.ui_components import load_custom_css, render_page_header, render_empty_state, stat_card, render_page_guide, render_info_box
from common.navigation import render_sidebar

load_custom_css()

render_sidebar()

render_page_header(
    "📋 多智能体执行记录",
    "追踪和查看多智能体协作工作流的执行历史，包括任务状态、Agent调用顺序、执行耗时和错误信息。"
)

render_page_guide(
    "操作指南",
    [
        "通过状态、类型、时间范围等筛选条件快速定位目标任务",
        "展开任务卡片查看 Agent 执行时间线、耗时和错误详情",
        "使用自动刷新功能实时监控正在运行的任务状态",
        "支持导出任务记录为 JSON 格式，便于离线分析",
    ]
)

status_colors = {
    "success": "#10b981",
    "completed": "#10b981",
    "running": "#f59e0b",
    "failed": "#ef4444",
    "pending": "#6366f1",
    "skipped": "#94a3b8"
}

status_labels = {
    "success": "成功",
    "completed": "已完成",
    "running": "运行中",
    "failed": "失败",
    "pending": "待执行",
    "skipped": "已跳过"
}

PAGE_SIZE = 5


def format_datetime(dt):
    return dt.strftime("%Y-%m-%d %H:%M:%S") if dt else "--"


def format_duration(seconds):
    if not seconds:
        return "--"
    if seconds < 60:
        return f"{int(seconds)}秒"
    elif seconds < 3600:
        return f"{int(seconds // 60)}分{int(seconds % 60)}秒"
    else:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        return f"{hours}小时{minutes}分"


# session state
if "log_page" not in st.session_state:
    st.session_state.log_page = 0
if "log_auto_refresh" not in st.session_state:
    st.session_state.log_auto_refresh = False
if "log_status_filter" not in st.session_state:
    st.session_state.log_status_filter = ""
if "log_type_filter" not in st.session_state:
    st.session_state.log_type_filter = ""
if "log_time_filter" not in st.session_state:
    st.session_state.log_time_filter = ""


db = SessionLocal()

try:
    tasks = get_all_tasks(db)

    if tasks:
        total = len(tasks)
        completed_count = sum(1 for t in tasks if t.status in ("success", "completed"))
        failed_count = sum(1 for t in tasks if t.status == "failed")
        running_count = sum(1 for t in tasks if t.status == "running")
        pending_count = sum(1 for t in tasks if t.status == "pending")

        # ---- 刷新与自动刷新 ----
        col_refresh, col_auto, col_export, col_clear = st.columns([1, 1, 1, 1])
        with col_refresh:
            if st.button("🔄 刷新", key="agent_logs_refresh", use_container_width=True):
                st.session_state.log_page = 0
                st.rerun()
        with col_auto:
            auto_refresh = st.toggle("⏱️ 自动刷新 (30秒)", key="agent_logs_auto_refresh",
                                     value=st.session_state.log_auto_refresh)
            if auto_refresh != st.session_state.log_auto_refresh:
                st.session_state.log_auto_refresh = auto_refresh
        with col_export:
            if st.button("📥 导出全部日志", key="export_logs", use_container_width=True):
                export_data = []
                for task in tasks:
                    logs = get_agent_execution_logs(db, task.task_id)
                    export_data.append({
                        "task_id": task.task_id,
                        "task_type": task.task_type,
                        "status": task.status,
                        "created_at": task.created_at.isoformat() if task.created_at else None,
                        "started_at": task.started_at.isoformat() if task.started_at else None,
                        "completed_at": task.completed_at.isoformat() if task.completed_at else None,
                        "error_message": task.error_message,
                        "agent_logs": [
                            {
                                "agent_name": log.agent_name,
                                "status": log.status,
                                "started_at": log.started_at.isoformat() if log.started_at else None,
                                "completed_at": log.completed_at.isoformat() if log.completed_at else None,
                                "duration": log.duration,
                                "input_summary": log.input_summary,
                                "output_summary": log.output_summary,
                                "error_message": log.error_message,
                            }
                            for log in logs
                        ]
                    })
                export_json = json.dumps(export_data, ensure_ascii=False, indent=2)
                st.download_button(
                    "📥 下载 JSON",
                    export_json,
                    file_name=f"agent_logs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                    mime="application/json",
                    key="dl_logs_json"
                )
        with col_clear:
            clear_confirm = st.session_state.get("confirm_clear_logs", False)
            if clear_confirm:
                col_yes, col_no = st.columns(2)
                with col_yes:
                    if st.button("✅ 确认", key="clear_logs_confirm_btn", use_container_width=True, type="primary"):
                        from database.models import WorkflowTask, AgentExecutionLog
                        db_clear = SessionLocal()
                        try:
                            db_clear.query(AgentExecutionLog).delete()
                            db_clear.query(WorkflowTask).delete()
                            db_clear.commit()
                            st.session_state["confirm_clear_logs"] = False
                            st.session_state.log_page = 0
                            st.success("所有日志已清除")
                            st.rerun()
                        except Exception as e:
                            st.error(f"清除失败: {e}")
                        finally:
                            db_clear.close()
                with col_no:
                    if st.button("❌ 取消", key="clear_logs_cancel_btn", use_container_width=True):
                        st.session_state["confirm_clear_logs"] = False
                        st.rerun()
            else:
                if st.button("🗑️ 清除日志", key="clear_logs_btn", use_container_width=True):
                    st.session_state["confirm_clear_logs"] = True
                    st.rerun()

        # 自动刷新逻辑
        if st.session_state.log_auto_refresh:
            import time
            time.sleep(30)
            st.rerun()

        # ---- 统计卡片 ----
        col1, col2, col3, col4, col5 = st.columns(5)
        with col1:
            stat_card("总任务数", total, "📋", "primary")
        with col2:
            stat_card("已完成", completed_count, "✅", "success")
        with col3:
            stat_card("运行中", running_count, "🚀", "warning")
        with col4:
            stat_card("失败", failed_count, "❌", "error")
        with col5:
            stat_card("待执行", pending_count, "⏳", "info")

        # ---- 筛选条件 ----
        st.markdown("---")

        now = datetime.now()
        today_count = sum(1 for t in tasks if t.created_at and t.created_at.date() >= now.date())
        week_start = now - timedelta(days=now.weekday())
        week_count = sum(1 for t in tasks if t.created_at and t.created_at.date() >= week_start.date())
        month_count = sum(1 for t in tasks if t.created_at and t.created_at.month == now.month)

        type_counts = {}
        for t in tasks:
            tt = t.task_type or "unknown"
            type_counts[tt] = type_counts.get(tt, 0) + 1

        st.html("""
        <div style="font-size: 14px; font-weight: 600; color: #1e293b; margin-bottom: 8px;">🔍 筛选任务</div>
        """)
        col_status, col_type, col_time, col_search = st.columns(4)

        with col_status:
            status_filter = st.selectbox(
                "状态筛选",
                [
                    f"全部状态 ({total})",
                    f"已完成 ({completed_count})",
                    f"运行中 ({running_count})",
                    f"失败 ({failed_count})",
                    f"待执行 ({pending_count})",
                ],
                key="log_status_filter"
            )

        with col_type:
            type_options = [f"全部类型 ({total})"]
            for tt, cnt in sorted(type_counts.items()):
                type_options.append(f"{tt} ({cnt})")
            type_filter = st.selectbox(
                "任务类型",
                type_options,
                key="log_type_filter"
            )

        with col_time:
            time_filter = st.selectbox(
                "时间范围",
                [
                    f"全部时间 ({total})",
                    f"今天 ({today_count})",
                    f"本周 ({week_count})",
                    f"本月 ({month_count})",
                ],
                key="log_time_filter"
            )

        with col_search:
            search_text = st.text_input(
                "搜索",
                placeholder="搜索任务ID或类型...",
                key="log_search_text"
            )

        # 筛选任务
        filtered_tasks = []
        for task in tasks:
            if status_filter.startswith("已完成") and task.status not in ("success", "completed"):
                continue
            if status_filter.startswith("运行中") and task.status != "running":
                continue
            if status_filter.startswith("失败") and task.status != "failed":
                continue
            if status_filter.startswith("待执行") and task.status != "pending":
                continue

            if not type_filter.startswith("全部类型"):
                filter_type = type_filter.split(" (")[0]
                if task.task_type != filter_type:
                    continue

            if time_filter.startswith("今天"):
                if not task.created_at or task.created_at.date() < now.date():
                    continue
            elif time_filter.startswith("本周"):
                if not task.created_at or task.created_at.date() < week_start.date():
                    continue
            elif time_filter.startswith("本月"):
                if not task.created_at or task.created_at.month != now.month:
                    continue

            if search_text:
                search_lower = search_text.lower()
                task_id_lower = (task.task_id or "").lower()
                task_type_lower = (task.task_type or "").lower()
                if search_lower not in task_id_lower and search_lower not in task_type_lower:
                    continue

            filtered_tasks.append(task)

        st.markdown("---")

        # ---- 分页 ----
        total_filtered = len(filtered_tasks)
        total_pages = max(1, (total_filtered + PAGE_SIZE - 1) // PAGE_SIZE)
        if st.session_state.log_page >= total_pages:
            st.session_state.log_page = 0
        start_idx = st.session_state.log_page * PAGE_SIZE
        end_idx = min(start_idx + PAGE_SIZE, total_filtered)
        page_tasks = filtered_tasks[start_idx:end_idx]

        st.html(f"""
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;">
            <span style="font-size: 14px; font-weight: 600; color: #1e293b;">📋 任务列表</span>
            <span style="font-size: 13px; color: #64748b;">
                显示 {start_idx + 1}-{end_idx} / 共 {total_filtered} 个任务
            </span>
        </div>
        """)

        if not page_tasks:
            render_empty_state("🔍", "无匹配任务", "调整筛选条件查看更多任务记录。")
        else:
            for task in page_tasks:
                if task.started_at and task.completed_at:
                    duration = (task.completed_at - task.started_at).total_seconds()
                else:
                    duration = None

                logs = get_agent_execution_logs(db, task.task_id)
                status_color = status_colors.get(task.status, '#64748b')
                status_label = status_labels.get(task.status, task.status)

                # 构建 Agent 时间线
                log_timeline_html = ""
                if logs:
                    for log in logs:
                        log_status_color = status_colors.get(log.status, '#64748b')
                        log_status_label = status_labels.get(log.status, log.status)
                        error_html = ""
                        if log.error_message:
                            error_html = f"""
                            <div style="margin-top: 8px; padding: 8px; background-color: #fef2f2; border-radius: 4px; border-left: 3px solid #ef4444;">
                                <div style="font-size: 11px; color: #dc2626;">{log.error_message[:200]}</div>
                            </div>
                            """
                        log_timeline_html += f"""
                        <div style="position: relative; margin-bottom: 16px;">
                            <div style="position: absolute; left: -20px; top: 4px; width: 10px; height: 10px; border-radius: 50%; background-color: {log_status_color}; border: 2px solid white;"></div>
                            <div style="background-color: #f8fafc; padding: 14px; border-radius: 8px; border: 1px solid #e2e8f0;">
                                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                                    <div>
                                        <div style="font-size: 14px; font-weight: 600; color: #1e293b;">{log.agent_name}</div>
                                        <div style="font-size: 11px; color: #94a3b8;">{format_datetime(log.started_at)} · {log.duration or 0}s</div>
                                    </div>
                                    <span style="background-color: {log_status_color}20; color: {log_status_color}; padding: 4px 10px; border-radius: 12px; font-size: 12px; font-weight: 500;">
                                        {log_status_label}
                                    </span>
                                </div>
                                <div style="font-size: 12px; color: #64748b; margin-bottom: 4px;">输入: {log.input_summary[:80] if log.input_summary else '--'}</div>
                                <div style="font-size: 12px; color: #475569;">输出: {log.output_summary[:100] if log.output_summary else '--'}</div>
                                {error_html}
                            </div>
                        </div>
                        """
                else:
                    log_timeline_html = """
                    <div style="text-align: center; padding: 20px; color: #94a3b8;">
                        <div style="font-size: 24px; margin-bottom: 8px;">📭</div>
                        <div style="font-size: 13px;">暂无Agent执行记录</div>
                    </div>
                    """

                error_html = ""
                if task.error_message:
                    error_html = f"""
                    <div style="margin-top: 16px; padding: 12px; background-color: #fef2f2; border-left: 4px solid #ef4444; border-radius: 0 8px 8px 0;">
                        <div style="font-size: 13px; font-weight: 500; color: #dc2626; margin-bottom: 4px;">任务错误</div>
                        <div style="font-size: 12px; color: #991b1b;">{task.error_message[:300]}</div>
                    </div>
                    """

                task_type_display = (task.task_type or "").replace("_", " ").title()

                st.html(f"""
                <div style="background-color: #ffffff; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1); overflow: hidden; margin-bottom: 16px;">
                    <div style="padding: 16px 20px; display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #e2e8f0;">
                        <div style="display: flex; align-items: center; gap: 12px;">
                            <div style="width: 10px; height: 10px; border-radius: 50%; background-color: {status_color};"></div>
                            <div>
                                <div style="font-size: 15px; font-weight: 600; color: #1e293b;">{task_type_display}</div>
                                <div style="font-size: 12px; color: #94a3b8;">ID: {(task.task_id or '')[:8]}...</div>
                            </div>
                        </div>
                        <div style="display: flex; align-items: center; gap: 20px;">
                            <div style="text-align: right;">
                                <div style="font-size: 12px; font-weight: 500; color: #64748b;">耗时</div>
                                <div style="font-size: 14px; color: #1e293b;">{format_duration(duration) if duration else '--'}</div>
                            </div>
                            <div style="text-align: right;">
                                <div style="font-size: 12px; font-weight: 500; color: #64748b;">开始时间</div>
                                <div style="font-size: 14px; color: #1e293b;">{format_datetime(task.started_at)}</div>
                            </div>
                            <span style="background-color: {status_color}20; color: {status_color}; padding: 6px 12px; border-radius: 20px; font-size: 13px; font-weight: 500;">
                                {status_label}
                            </span>
                        </div>
                    </div>

                    <div style="padding: 20px;">
                        <div style="display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 16px; margin-bottom: 20px;">
                            <div style="background-color: #f8fafc; padding: 12px; border-radius: 8px;">
                                <div style="font-size: 11px; color: #64748b; margin-bottom: 4px;">任务ID</div>
                                <div style="font-size: 13px; color: #1e293b; font-family: monospace;">{task.task_id}</div>
                            </div>
                            <div style="background-color: #f8fafc; padding: 12px; border-radius: 8px;">
                                <div style="font-size: 11px; color: #64748b; margin-bottom: 4px;">结束时间</div>
                                <div style="font-size: 13px; color: #1e293b;">{format_datetime(task.completed_at) if task.completed_at else '--'}</div>
                            </div>
                            <div style="background-color: #f8fafc; padding: 12px; border-radius: 8px;">
                                <div style="font-size: 11px; color: #64748b; margin-bottom: 4px;">Agent执行数量</div>
                                <div style="font-size: 13px; color: #1e293b;">{len(logs)} 个</div>
                            </div>
                        </div>

                        <div style="font-size: 14px; font-weight: 600; color: #1e293b; margin-bottom: 16px;">Agent执行时间线</div>

                        <div style="position: relative; padding-left: 24px;">
                            <div style="position: absolute; left: 6px; top: 0; bottom: 0; width: 2px; background-color: #e2e8f0;"></div>
                            {log_timeline_html}
                        </div>

                        {error_html}
                    </div>
                </div>
                """)

            # 分页导航
            if total_pages > 1:
                col_prev, col_page_info, col_next = st.columns([1, 3, 1])
                with col_prev:
                    if st.button("◀ 上一页", disabled=st.session_state.log_page == 0, use_container_width=True,
                                 key="log_prev"):
                        st.session_state.log_page = max(0, st.session_state.log_page - 1)
                        st.rerun()
                with col_page_info:
                    # 页码按钮
                    page_buttons = st.columns(min(total_pages, 10))
                    for i in range(min(total_pages, 10)):
                        with page_buttons[i]:
                            page_label = str(i + 1)
                            if i == st.session_state.log_page:
                                st.button(page_label, key=f"log_page_{i}", type="primary", use_container_width=True,
                                          disabled=True)
                            else:
                                if st.button(page_label, key=f"log_page_{i}", type="secondary",
                                             use_container_width=True):
                                    st.session_state.log_page = i
                                    st.rerun()
                with col_next:
                    if st.button("下一页 ▶", disabled=st.session_state.log_page >= total_pages - 1,
                                 use_container_width=True, key="log_next"):
                        st.session_state.log_page = min(total_pages - 1, st.session_state.log_page + 1)
                        st.rerun()
    else:
        st.html("""
        <div style="text-align: center; padding: 60px 20px; max-width: 500px; margin: 0 auto;">
            <div style="font-size: 64px; margin-bottom: 20px;">📋</div>
            <div style="font-size: 20px; font-weight: 600; color: #1e293b; margin-bottom: 12px;">暂无任务记录</div>
            <div style="font-size: 14px; color: #64748b; line-height: 1.8; margin-bottom: 24px;">
                系统尚未执行任何工作流任务。<br>
                执行科研问答、论文对比或生成科研思路后，将在此显示执行记录。
            </div>
            <div style="background-color: #f8fafc; border-radius: 10px; padding: 16px 20px; text-align: left; display: inline-block;">
                <div style="font-size: 13px; font-weight: 600; color: #475569; margin-bottom: 10px;">💡 快速开始</div>
                <div style="font-size: 12px; color: #64748b; line-height: 1.8;">
                    🗣️ 前往「论文知识库问答」向知识库提问<br>
                    🔄 前往「多论文对比」进行论文对比分析<br>
                    💡 前往「科研思路与实验设计」生成科研思路
                </div>
            </div>
        </div>
        """)

except Exception as e:
    render_empty_state("❌", "加载失败", f"获取任务记录时发生错误: {str(e)}")

finally:
    db.close()