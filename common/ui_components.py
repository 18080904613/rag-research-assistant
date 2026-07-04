import streamlit as st
from datetime import datetime

def load_custom_css():
    st.html("""
    <style>
    :root {
        --primary-color: #6366f1;
        --primary-light: #818cf8;
        --primary-dark: #4f46e5;
        --secondary-color: #06b6d4;
        --success-color: #10b981;
        --warning-color: #f59e0b;
        --error-color: #ef4444;
        --info-color: #3b82f6;
        --bg-color: #f8fafc;
        --card-bg: #ffffff;
        --text-primary: #1e293b;
        --text-secondary: #64748b;
        --border-color: #e2e8f0;
        --shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
        --shadow-lg: 0 10px 15px -3px rgba(0, 0, 0, 0.1), 0 4px 6px -2px rgba(0, 0, 0, 0.05);
        --radius: 12px;
        --radius-lg: 16px;
        --radius-sm: 8px;
    }
    
    .stApp {
        background-color: var(--bg-color);
        font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
    }
    
    [data-testid="stSidebarNav"] {
        display: none;
    }
    
    .main-content {
        padding: 24px;
        max-width: 1400px;
        margin: 0 auto;
    }
    
    .page-header {
        margin-bottom: 32px;
    }
    
    .page-title {
        font-size: 28px;
        font-weight: 700;
        color: var(--text-primary);
        margin: 0 0 8px 0;
    }
    
    .page-subtitle {
        font-size: 15px;
        color: var(--text-secondary);
        margin: 0;
    }
    
    .stat-card {
        background: linear-gradient(135deg, var(--primary-color) 0%, var(--primary-dark) 100%);
        border-radius: var(--radius-lg);
        padding: 24px;
        color: white;
        box-shadow: var(--shadow);
        transition: transform 0.2s, box-shadow 0.2s;
        text-align: center;
    }
    
    .stat-card:hover {
        transform: translateY(-2px);
        box-shadow: var(--shadow-lg);
    }
    
    .stat-icon {
        font-size: 32px;
        margin-bottom: 12px;
    }
    
    .stat-number {
        font-size: 36px;
        font-weight: 700;
        line-height: 1.2;
    }
    
    .stat-label {
        font-size: 13px;
        opacity: 0.9;
        margin-top: 8px;
        font-weight: 500;
    }
    
    .paper-card {
        background-color: var(--card-bg);
        border-radius: var(--radius);
        padding: 24px;
        border: 1px solid var(--border-color);
        box-shadow: var(--shadow);
        margin-bottom: 16px;
        transition: border-color 0.2s, box-shadow 0.2s;
    }
    
    .paper-card:hover {
        border-color: var(--primary-color);
        box-shadow: var(--shadow-lg);
    }
    
    .paper-card-header {
        display: flex;
        justify-content: space-between;
        align-items: flex-start;
        margin-bottom: 16px;
    }
    
    .paper-card-title {
        font-size: 17px;
        font-weight: 600;
        color: var(--text-primary);
        margin: 0 0 8px 0;
        line-height: 1.4;
    }
    
    .paper-card-meta {
        font-size: 13px;
        color: var(--text-secondary);
        margin: 0;
    }
    
    .tag {
        display: inline-flex;
        align-items: center;
        padding: 4px 10px;
        border-radius: 20px;
        font-size: 12px;
        font-weight: 500;
        margin-right: 6px;
        margin-bottom: 6px;
    }
    
    .tag-primary { background-color: #e0e7ff; color: var(--primary-dark); }
    .tag-success { background-color: #d1fae5; color: #065f46; }
    .tag-warning { background-color: #fef3c7; color: #92400e; }
    .tag-info { background-color: #dbeafe; color: #1e40af; }
    .tag-error { background-color: #fee2e2; color: #991b1b; }
    .tag-secondary { background-color: #f1f5f9; color: #64748b; }
    
    .status-dot {
        width: 10px;
        height: 10px;
        border-radius: 50%;
        display: inline-block;
        margin-right: 6px;
    }
    
    .status-online { background-color: var(--success-color); animation: pulse 2s infinite; }
    .status-offline { background-color: var(--error-color); }
    .status-warning { background-color: var(--warning-color); }
    
    @keyframes pulse {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.5; }
    }
    
    .btn-primary {
        background: linear-gradient(135deg, var(--primary-color) 0%, var(--primary-dark) 100%);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 10px 24px;
        font-weight: 600;
        cursor: pointer;
        font-size: 14px;
        transition: transform 0.2s, box-shadow 0.2s;
        display: inline-flex;
        align-items: center;
        gap: 6px;
    }
    
    .btn-primary:hover {
        transform: translateY(-1px);
        box-shadow: 0 4px 12px rgba(99, 102, 241, 0.35);
    }
    
    .btn-secondary {
        background-color: var(--card-bg);
        color: var(--text-primary);
        border: 1px solid var(--border-color);
        border-radius: 8px;
        padding: 10px 20px;
        font-weight: 500;
        cursor: pointer;
        font-size: 14px;
        transition: background-color 0.2s, border-color 0.2s;
        display: inline-flex;
        align-items: center;
        gap: 6px;
    }
    
    .btn-secondary:hover {
        background-color: #f8fafc;
        border-color: var(--primary-color);
    }
    
    .btn-danger {
        background-color: #fef2f2;
        color: var(--error-color);
        border: 1px solid #fecaca;
        border-radius: 8px;
        padding: 8px 16px;
        font-weight: 500;
        cursor: pointer;
        font-size: 13px;
        transition: background-color 0.2s;
        display: inline-flex;
        align-items: center;
        gap: 4px;
    }
    
    .btn-danger:hover {
        background-color: #fee2e2;
    }
    
    .btn-sm {
        padding: 6px 14px;
        font-size: 12px;
    }
    
    .progress-container {
        margin: 16px 0;
    }
    
    .progress-bar {
        height: 8px;
        background-color: #e2e8f0;
        border-radius: 4px;
        overflow: hidden;
    }
    
    .progress-fill {
        height: 100%;
        background: linear-gradient(90deg, var(--primary-color) 0%, var(--secondary-color) 100%);
        border-radius: 4px;
        transition: width 0.3s ease;
    }
    
    .progress-text {
        font-size: 13px;
        color: var(--text-secondary);
        margin-top: 8px;
    }
    
    .chat-container {
        max-width: 100%;
        margin: 0;
    }
    
    .chat-message {
        display: flex;
        margin-bottom: 16px;
        animation: fadeIn 0.3s ease;
    }
    
    @keyframes fadeIn {
        from { opacity: 0; transform: translateY(10px); }
        to { opacity: 1; transform: translateY(0); }
    }
    
    .user-message { justify-content: flex-end; }
    .assistant-message { justify-content: flex-start; }
    
    .message-bubble {
        max-width: 75%;
        padding: 14px 18px;
        border-radius: 18px;
        font-size: 14px;
        line-height: 1.6;
        position: relative;
    }
    
    .user-bubble {
        background: linear-gradient(135deg, var(--primary-color) 0%, var(--primary-dark) 100%);
        color: white;
        border-bottom-right-radius: 4px;
        box-shadow: var(--shadow);
    }
    
    .assistant-bubble {
        background-color: var(--card-bg);
        color: var(--text-primary);
        border-bottom-left-radius: 4px;
        border: 1px solid var(--border-color);
        box-shadow: var(--shadow);
    }
    
    .avatar {
        width: 36px;
        height: 36px;
        border-radius: 50%;
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 18px;
        flex-shrink: 0;
        margin: 0 10px;
    }
    
    .avatar-user { background-color: #e2e8f0; }
    .avatar-assistant { 
        background: linear-gradient(135deg, var(--primary-color) 0%, var(--primary-dark) 100%); 
        color: white; 
    }
    
    .typing-indicator {
        display: flex;
        align-items: center;
        gap: 4px;
        padding: 12px 18px;
        background-color: var(--card-bg);
        border-radius: 18px;
        border-bottom-left-radius: 4px;
        border: 1px solid var(--border-color);
        width: fit-content;
    }
    
    .typing-dot {
        width: 6px;
        height: 6px;
        background-color: #94a3b8;
        border-radius: 50%;
        animation: typing 1.4s infinite ease-in-out;
    }
    
    .typing-dot:nth-child(1) { animation-delay: 0s; }
    .typing-dot:nth-child(2) { animation-delay: 0.2s; }
    .typing-dot:nth-child(3) { animation-delay: 0.4s; }
    
    @keyframes typing {
        0%, 80%, 100% { transform: scale(0.6); opacity: 0.5; }
        40% { transform: scale(1); opacity: 1; }
    }
    
    .idea-card {
        background-color: var(--card-bg);
        border-radius: var(--radius);
        padding: 20px;
        border-left: 4px solid var(--warning-color);
        box-shadow: var(--shadow);
        margin-bottom: 16px;
    }
    
    .idea-card.high { border-left-color: var(--error-color); background-color: #fef2f2; }
    .idea-card.medium { border-left-color: var(--warning-color); background-color: #fffbeb; }
    .idea-card.low { border-left-color: var(--success-color); background-color: #f0fdf4; }
    
    .exp-plan-card {
        background-color: #eff6ff;
        border-radius: var(--radius);
        padding: 20px;
        border-left: 4px solid var(--info-color);
        box-shadow: var(--shadow);
        margin-bottom: 16px;
    }
    
    .step-number {
        display: inline-flex;
        align-items: center;
        justify-content: center;
        width: 24px;
        height: 24px;
        background-color: var(--info-color);
        color: white;
        border-radius: 50%;
        font-size: 12px;
        font-weight: bold;
        margin-right: 8px;
    }
    
    .table-container {
        overflow-x: auto;
        background-color: var(--card-bg);
        border-radius: var(--radius);
        box-shadow: var(--shadow);
        border: 1px solid var(--border-color);
        margin-bottom: 16px;
    }
    
    .data-table {
        width: 100%;
        border-collapse: collapse;
    }
    
    .data-table th,
    .data-table td {
        padding: 12px 16px;
        text-align: left;
        border-bottom: 1px solid var(--border-color);
        font-size: 14px;
    }
    
    .data-table th {
        background-color: #f8fafc;
        font-weight: 600;
        color: var(--text-secondary);
        font-size: 12px;
        text-transform: uppercase;
        letter-spacing: 0.5px;
    }
    
    .data-table tr:hover {
        background-color: #f8fafc;
    }
    
    .data-table tr:last-child td {
        border-bottom: none;
    }
    
    .agent-timeline {
        position: relative;
        padding-left: 30px;
    }
    
    .agent-timeline::before {
        content: '';
        position: absolute;
        left: 8px;
        top: 0;
        bottom: 0;
        width: 2px;
        background-color: var(--border-color);
    }
    
    .agent-node {
        position: relative;
        margin-bottom: 20px;
        padding: 16px;
        background-color: var(--card-bg);
        border-radius: var(--radius);
        border: 1px solid var(--border-color);
        box-shadow: var(--shadow);
    }
    
    .agent-node::before {
        content: '';
        position: absolute;
        left: -22px;
        top: 20px;
        width: 12px;
        height: 12px;
        background-color: var(--primary-color);
        border-radius: 50%;
        border: 3px solid white;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1);
    }
    
    .agent-node.success::before { background-color: var(--success-color); }
    .agent-node.failed::before { background-color: var(--error-color); }
    .agent-node.pending::before { background-color: var(--warning-color); }
    .agent-node.running::before { 
        background-color: var(--info-color); 
        animation: pulse 1.5s infinite; 
    }
    
    .empty-state {
        text-align: center;
        padding: 60px 20px;
        color: var(--text-secondary);
    }
    
    .empty-state-icon {
        font-size: 64px;
        margin-bottom: 16px;
        opacity: 0.5;
    }
    
    .empty-state-title {
        font-size: 18px;
        font-weight: 600;
        color: var(--text-primary);
        margin: 0 0 8px 0;
    }
    
    .empty-state-desc {
        font-size: 14px;
        margin: 0 0 16px 0;
    }
    
    .form-section {
        background-color: var(--card-bg);
        border-radius: var(--radius);
        padding: 24px;
        border: 1px solid var(--border-color);
        box-shadow: var(--shadow);
        margin-bottom: 20px;
    }
    
    .form-section-title {
        font-size: 16px;
        font-weight: 600;
        color: var(--text-primary);
        margin: 0 0 16px 0;
        padding-bottom: 12px;
        border-bottom: 1px solid var(--border-color);
    }
    
    .info-box {
        background-color: #eff6ff;
        border-left: 4px solid var(--info-color);
        padding: 16px 20px;
        border-radius: 0 var(--radius) var(--radius) 0;
        margin-bottom: 16px;
    }
    
    .info-box.success { background-color: #f0fdf4; border-left-color: var(--success-color); }
    .info-box.warning { background-color: #fffbeb; border-left-color: var(--warning-color); }
    .info-box.error { background-color: #fef2f2; border-left-color: var(--error-color); }
    
    .info-box-title {
        font-weight: 600;
        font-size: 14px;
        margin: 0 0 4px 0;
    }
    
    .info-box-desc {
        font-size: 13px;
        color: var(--text-secondary);
        margin: 0;
    }
    
    .collapsible-section {
        background-color: var(--card-bg);
        border-radius: var(--radius);
        border: 1px solid var(--border-color);
        box-shadow: var(--shadow);
        margin-bottom: 16px;
        overflow: hidden;
    }
    
    .collapsible-header {
        padding: 16px 20px;
        cursor: pointer;
        display: flex;
        justify-content: space-between;
        align-items: center;
        font-weight: 600;
        font-size: 14px;
        color: var(--text-primary);
        transition: background-color 0.2s;
    }
    
    .collapsible-header:hover {
        background-color: #f8fafc;
    }
    
    .collapsible-content {
        padding: 0 20px 20px;
        color: var(--text-secondary);
        font-size: 14px;
        line-height: 1.6;
    }
    
    .divider {
        border: none;
        border-top: 1px solid var(--border-color);
        margin: 24px 0;
    }
    
    .filter-bar {
        display: flex;
        flex-wrap: wrap;
        gap: 12px;
        align-items: center;
        padding: 16px 20px;
        background-color: var(--card-bg);
        border-radius: var(--radius);
        border: 1px solid var(--border-color);
        margin-bottom: 20px;
    }
    
    .score-bar {
        height: 6px;
        background-color: #e2e8f0;
        border-radius: 3px;
        overflow: hidden;
        margin: 8px 0;
    }
    
    .score-fill {
        height: 100%;
        border-radius: 3px;
        transition: width 0.3s ease;
    }
    
    .score-fill.high { background: linear-gradient(90deg, var(--success-color), #34d399); }
    .score-fill.medium { background: linear-gradient(90deg, var(--warning-color), #fbbf24); }
    .score-fill.low { background: linear-gradient(90deg, var(--error-color), #f87171); }
    
    .source-citation {
        background-color: #f8fafc;
        border-left: 3px solid var(--primary-color);
        padding: 12px 16px;
        margin: 12px 0;
        border-radius: 0 8px 8px 0;
        font-size: 13px;
        color: var(--text-secondary);
    }
    
    .source-citation-title {
        font-weight: 600;
        color: var(--text-primary);
        margin-bottom: 4px;
    }
    
    .stSelectbox>div>div { border-radius: var(--radius-sm); border-color: var(--border-color); }
    .stTextInput>div>div>input { border-radius: var(--radius-sm); border-color: var(--border-color); }
    .stTextArea>div>div>textarea { border-radius: var(--radius-sm); border-color: var(--border-color); }
    .stSlider>div>div>div { color: var(--primary-color); }
    .stCheckbox>div>label { font-size: 14px; }
    .stButton>button { border-radius: var(--radius-sm); }
    
    .fade-enter { opacity: 0; transform: translateY(10px); }
    .fade-enter-active { opacity: 1; transform: translateY(0); transition: opacity 0.3s, transform 0.3s; }
    
    @media (max-width: 768px) {
        .main-content { padding: 16px; }
        .page-title { font-size: 22px; }
        .message-bubble { max-width: 90%; }
        .paper-card-header { flex-direction: column; gap: 12px; }
    }
    </style>
    """)

def stat_card(label, value, icon="📊", color="primary"):
    colors = {
        "primary": "linear-gradient(135deg, #6366f1 0%, #4f46e5 100%)",
        "success": "linear-gradient(135deg, #10b981 0%, #059669 100%)",
        "warning": "linear-gradient(135deg, #f59e0b 0%, #d97706 100%)",
        "info": "linear-gradient(135deg, #3b82f6 0%, #2563eb 100%)",
        "error": "linear-gradient(135deg, #ef4444 0%, #dc2626 100%)",
        "secondary": "linear-gradient(135deg, #06b6d4 0%, #0891b2 100%)"
    }
    st.html(f"""
    <div class="stat-card" style="background: {colors.get(color, colors['primary'])}">
        <div class="stat-icon">{icon}</div>
        <div class="stat-number">{value}</div>
        <div class="stat-label">{label}</div>
    </div>
    """)

def paper_card(paper, show_actions=True, compact=False):
    tags = []
    if paper.is_favorite:
        tags.append('<span class="tag tag-success">已收藏</span>')
    if paper.is_indexed:
        tags.append('<span class="tag tag-primary">已入库</span>')
    if paper.source == 'arxiv':
        tags.append('<span class="tag tag-info">arXiv</span>')
    if paper.source == 'upload':
        tags.append('<span class="tag tag-secondary">上传</span>')
    
    date_str = paper.submitted_date.strftime('%Y-%m-%d') if paper.submitted_date else '未知日期'
    
    st.html(f"""
    <div class="paper-card">
        <div class="paper-card-header">
            <div style="flex: 1;">
                <h3 class="paper-card-title">{paper.title}</h3>
                <p class="paper-card-meta">{paper.authors}</p>
                <p style="font-size: 12px; color: #94a3b8; margin: 4px 0;">
                    {date_str} | {paper.categories or '未分类'}
                </p>
            </div>
            <div style="display: flex; flex-wrap: wrap; gap: 6px; justify-content: flex-end;">
                {' '.join(tags)}
            </div>
        </div>
        <p style="font-size: 14px; color: #475569; line-height: 1.6; margin-bottom: 16px;">
            {paper.abstract[:300]}{'...' if len(paper.abstract) > 300 else ''}
        </p>
        {show_actions and f'''
        <div style="display: flex; gap: 8px; flex-wrap: wrap;">
            {f'<a href="{paper.paper_url}" target="_blank" class="btn-secondary btn-sm" style="text-decoration: none;">🔗 arXiv</a>' if paper.paper_url else ''}
            {f'<a href="{paper.pdf_url}" target="_blank" class="btn-secondary btn-sm" style="text-decoration: none;">📄 PDF</a>' if paper.pdf_url else ''}
        </div>
        '''}
    </div>
    """)

def status_badge(status):
    status_map = {
        "success": {"class": "tag-success", "text": "成功"},
        "failed": {"class": "tag-error", "text": "失败"},
        "pending": {"class": "tag-warning", "text": "等待中"},
        "running": {"class": "tag-info", "text": "运行中"},
        "completed": {"class": "tag-success", "text": "已完成"}
    }
    info = status_map.get(status, {"class": "tag-info", "text": status})
    return f'<span class="tag {info["class"]}">{info["text"]}</span>'

def display_progress(stage, progress, total_steps):
    st.html(f"""
    <div class="progress-container">
        <div style="display: flex; justify-content: space-between; margin-bottom: 8px;">
            <span style="font-size: 14px; font-weight: 600; color: #1e293b;">{stage}</span>
            <span style="font-size: 14px; color: #64748b;">{progress}/{total_steps}</span>
        </div>
        <div class="progress-bar">
            <div class="progress-fill" style="width: {min((progress/total_steps)*100, 100)}%"></div>
        </div>
        <div class="progress-text">执行中...</div>
    </div>
    """)

def format_duration(seconds):
    if seconds is None:
        return "N/A"
    if seconds < 60:
        return f"{int(seconds)}秒"
    elif seconds < 3600:
        return f"{int(seconds//60)}分{int(seconds%60)}秒"
    else:
        hours = int(seconds // 3600)
        minutes = int((seconds % 3600) // 60)
        return f"{hours}小时{minutes}分钟"

def format_datetime(dt):
    if dt:
        return dt.strftime('%Y-%m-%d %H:%M:%S')
    return "N/A"

def render_agent_timeline(agent_logs):
    if not agent_logs:
        st.info("暂无Agent执行记录")
        return
    
    st.html('<div class="agent-timeline">')
    
    for i, log in enumerate(agent_logs):
        status_class = log.get("status", "pending")
        st.html(f"""
        <div class="agent-node {status_class}">
            <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                <div>
                    <strong style="font-size: 15px;">{log.get('agent_name', 'Unknown Agent')}</strong>
                    <span style="margin-left: 8px;">{status_badge(log.get('status', 'pending'))}</span>
                </div>
                <span style="font-size: 13px; color: #64748b;">{format_duration(log.get('duration', 0))}</span>
            </div>
            <p style="font-size: 14px; color: #475569; margin-bottom: 4px;">
                <strong>输入:</strong> {log.get('input_summary', '')[:100]}{'...' if len(log.get('input_summary', '')) > 100 else ''}
            </p>
            <p style="font-size: 14px; color: #475569;">
                <strong>输出:</strong> {log.get('output_summary', '')[:150]}{'...' if len(log.get('output_summary', '')) > 150 else ''}
            </p>
            {log.get('error_message') and f'<p style="font-size: 13px; color: #ef4444; margin-top: 8px;">❌ {log["error_message"]}</p>'}
        </div>
        """)
    
    st.html("</div>")

def render_empty_state(icon, title, description, action_button=None, action_text=None):
    st.html(f"""
    <div class="empty-state">
        <div class="empty-state-icon">{icon}</div>
        <div class="empty-state-title">{title}</div>
        <div class="empty-state-desc">{description}</div>
        {action_button and f'<button class="btn-primary">{action_text or "开始使用"}</button>'}
    </div>
    """)

def render_info_box(title, description, type="info"):
    type_class = {
        "info": "",
        "success": "success",
        "warning": "warning",
        "error": "error"
    }.get(type, "")
    
    st.html(f"""
    <div class="info-box {type_class}">
        <div class="info-box-title">{title}</div>
        <div class="info-box-desc">{description}</div>
    </div>
    """)

def render_filter_bar(filters):
    st.html('<div class="filter-bar">')
    for filter_name, filter_widget in filters.items():
        st.write(f"<span style='font-size: 14px; font-weight: 500; color: var(--text-secondary);'>{filter_name}:</span>")
        filter_widget
    st.html('</div>')

def render_score_bar(score, max_score=1.0):
    normalized = min(score / max_score, 1.0)
    if normalized >= 0.7:
        level = "high"
    elif normalized >= 0.4:
        level = "medium"
    else:
        level = "low"
    
    st.html(f"""
    <div class="score-bar">
        <div class="score-fill {level}" style="width: {normalized * 100}%"></div>
    </div>
    <div style="font-size: 12px; color: var(--text-secondary); text-align: right;">{score:.2f}/{max_score}</div>
    """)

def render_source_citation(title, source, snippet, score=None):
    st.html(f"""
    <div class="source-citation">
        <div class="source-citation-title">{title}</div>
        <div style="font-size: 12px; color: #94a3b8; margin-bottom: 6px;">来源: {source}</div>
        <div style="font-style: italic;">"{snippet[:200]}{'...' if len(snippet) > 200 else ''}"</div>
        {score is not None and f'<div style="font-size: 12px; color: var(--primary-color); margin-top: 4px;">相关性得分: {score:.4f}</div>'}
    </div>
    """)

def render_page_header(title, subtitle):
    st.html(f"""
    <div class="page-header">
        <h1 class="page-title">{title}</h1>
        <p class="page-subtitle">{subtitle}</p>
    </div>
    """)

def render_page_guide(title, steps, icon="📖"):
    """渲染页面操作指南"""
    steps_html = "".join([
        f'<div style="display: flex; align-items: flex-start; gap: 10px; margin-bottom: 8px;">'
        f'<span style="flex-shrink: 0; width: 22px; height: 22px; background-color: #6366f1; color: white; border-radius: 50%; display: flex; align-items: center; justify-content: center; font-size: 11px; font-weight: 600;">{i+1}</span>'
        f'<span style="font-size: 13px; color: #475569; line-height: 1.5;">{step}</span>'
        f'</div>'
        for i, step in enumerate(steps)
    ])
    st.html(f"""
    <div style="background-color: #eff6ff; border: 1px solid #bfdbfe; padding: 16px 20px; border-radius: 12px; margin-bottom: 20px;">
        <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 12px;">
            <span style="font-size: 18px;">{icon}</span>
            <span style="font-size: 14px; font-weight: 600; color: #1e40af;">{title}</span>
        </div>
        {steps_html}
    </div>
    """)

def render_confirm_dialog(message, confirm_key, confirm_text="确认删除", cancel_text="取消"):
    """渲染二次确认对话框"""
    col1, col2 = st.columns(2)
    confirmed = False
    with col1:
        if st.button(f"✅ {confirm_text}", key=f"confirm_{confirm_key}", use_container_width=True, type="primary"):
            confirmed = True
    with col2:
        if st.button(f"❌ {cancel_text}", key=f"cancel_{confirm_key}", use_container_width=True):
            st.session_state[confirm_key] = False
            st.rerun()
    return confirmed

def render_section_header(title, icon="", subtitle=""):
    """渲染分区标题"""
    st.html(f"""
    <div style="margin-bottom: 16px;">
        <div style="display: flex; align-items: center; gap: 8px;">
            {f'<span style="font-size: 20px;">{icon}</span>' if icon else ''}
            <span style="font-size: 16px; font-weight: 600; color: #1e293b;">{title}</span>
        </div>
        {f'<div style="font-size: 13px; color: #64748b; margin-top: 4px;">{subtitle}</div>' if subtitle else ''}
    </div>
    """)