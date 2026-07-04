import streamlit as st
import time
from datetime import datetime
from database.session import SessionLocal
from database.crud import (
    get_papers, get_paper_by_arxiv_id, create_paper_from_arxiv,
    get_indexed_papers, get_paper_count
)
from services.rag_config import (
    RAG_SUB_DIRECTIONS, VENUE_FILTER_OPTIONS,
    is_rag_related, classify_academic_level, is_high_level
)
from services.search_processing import process_paper_search
from services.task_manager import task_manager
from common.navigation import render_sidebar
from common.ui_components import (
    load_custom_css, render_page_header, render_empty_state,
    render_info_box, render_page_guide
)

st.set_page_config(page_title="RAG论文检索", layout="wide")

load_custom_css()
render_sidebar()

render_page_header(
    "🔍 RAG领域论文检索",
    "面向RAG研究方向的多来源、可筛选论文检索系统，整合arXiv、Semantic Scholar、Crossref、OpenAlex等数据源"
)

render_page_guide("操作指南", [
    "输入关键词并选择RAG子方向，点击搜索获取论文列表",
    "通过「高级筛选」面板按会议/期刊、学术等级、年份、作者等条件精确定位论文",
    "切换「仅RAG论文」开关过滤非RAG领域论文，「仅高水平论文」聚焦顶会/顶刊",
    "使用排序功能按相关度、时间、引用量或学术等级排列结果",
    "每篇论文支持收藏、查看详情、保存到知识库等操作",
])

# ============================================================
# Session State 初始化
# ============================================================
defaults = {
    "search_keyword": "retrieval augmented generation",
    "search_results": None,
    "search_info": None,
    "search_loading": False,
    "search_task_id": None,
    "saved_papers_set": set(),
    "favorited_papers": set(),
    "batch_saving": False,
    "search_page": 0,
    "search_sort": "relevance",
    "selected_for_save": set(),
    "show_advanced": False,
    "rag_only": True,
    "high_level_only": False,
    "selected_sources": ["arXiv"],
    "selected_sub_directions": [],
    "filter_source_type": "all",
    "filter_venue": "",
    "filter_academic_level": "all",
    "filter_year_from": 2020,
    "filter_year_to": datetime.now().year,
    "filter_author": "",
    "filter_has_pdf": False,
    "filter_has_code": False,
    "filter_favorited": False,
    "filter_in_kb": False,
    "active_filters": [],
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

PAGE_SIZE = 10

# ============================================================
# 辅助函数
# ============================================================
def add_active_filter(label, category, value):
    """添加活动筛选标签"""
    for f in st.session_state.active_filters:
        if f["category"] == category:
            st.session_state.active_filters.remove(f)
    if label:
        st.session_state.active_filters.append({
            "label": label, "category": category, "value": value
        })


def clear_filter(category):
    """清除特定筛选条件"""
    st.session_state.active_filters = [
        f for f in st.session_state.active_filters if f["category"] != category
    ]
    if category == "source_type":
        st.session_state.filter_source_type = "all"
    elif category == "venue":
        st.session_state.filter_venue = ""
    elif category == "academic_level":
        st.session_state.filter_academic_level = "all"
    elif category == "year":
        st.session_state.filter_year_from = 2020
        st.session_state.filter_year_to = datetime.now().year
    elif category == "author":
        st.session_state.filter_author = ""
    elif category == "sub_directions":
        st.session_state.selected_sub_directions = []
    elif category == "sources":
        st.session_state.selected_sources = ["arXiv"]


def get_academic_level_badge(level: str, label: str) -> str:
    """学术等级徽章"""
    colors = {
        "top_journal": ("#991b1b", "#fef2f2"),
        "top_conference": ("#991b1b", "#fef2f2"),
        "ccf_a": ("#c2410c", "#fff7ed"),
        "ccf_b": ("#b45309", "#fffbeb"),
        "ccf_c": ("#a16207", "#fefce8"),
        "other_journal": ("#64748b", "#f8fafc"),
        "other_conference": ("#64748b", "#f8fafc"),
        "preprint": ("#6366f1", "#eef2ff"),
        "unknown": ("#94a3b8", "#f8fafc"),
    }
    color, bg = colors.get(level, ("#94a3b8", "#f8fafc"))
    return f'<span style="background:{bg};color:{color};padding:2px 8px;border-radius:10px;font-size:11px;font-weight:600;">{label}</span>'


# ============================================================
# 搜索栏区域
# ============================================================
st.markdown("---")

col_kw, col_btn, col_rag = st.columns([3, 0.8, 1.5])

with col_kw:
    keyword_input = st.text_input(
        "搜索关键词",
        value=st.session_state.search_keyword,
        placeholder="输入关键词，如: retrieval augmented generation, multi-hop RAG, evidence selection...",
        key="keyword_input",
        label_visibility="collapsed"
    )
    if keyword_input != st.session_state.search_keyword:
        st.session_state.search_keyword = keyword_input

with col_btn:
    if st.button("🔍 搜索", type="primary", use_container_width=True, key="search_btn"):
        st.session_state.search_loading = True
        st.session_state.search_page = 0
        st.session_state.selected_for_save = set()
        st.rerun()

with col_rag:
    st.session_state.rag_only = st.toggle("仅显示RAG相关论文", value=st.session_state.rag_only, key="rag_only_toggle")

# ---- RAG 子方向快捷标签 ----
st.html("""
<div style="font-size: 12px; font-weight: 500; color: #1e293b; margin-bottom: 6px; margin-top: 4px;">
    🏷️ RAG子方向（点击选择，可多选）
</div>
""")

# 显示子方向标签
direction_names = list(RAG_SUB_DIRECTIONS.keys())
# 分成两行显示
row1 = direction_names[:8]
row2 = direction_names[8:]

for row_directions in [row1, row2]:
    cols = st.columns(len(row_directions))
    for i, direction in enumerate(row_directions):
        with cols[i]:
            is_selected = direction in st.session_state.selected_sub_directions
            label = f"{'✓ ' if is_selected else ''}{direction}"
            btn_type = "primary" if is_selected else "secondary"
            if st.button(label, key=f"dir_{direction}", use_container_width=True, type=btn_type):
                if is_selected:
                    st.session_state.selected_sub_directions.remove(direction)
                else:
                    st.session_state.selected_sub_directions.append(direction)
                st.rerun()

# ---- 快捷操作栏 ----
col_sources, col_sort, col_high, col_adv = st.columns([1.5, 1, 1, 0.8])

with col_sources:
    source_options = ["arXiv", "Semantic Scholar", "Crossref", "OpenAlex"]
    st.session_state.selected_sources = st.multiselect(
        "数据源",
        source_options,
        default=st.session_state.selected_sources,
        key="sources_multiselect",
        label_visibility="collapsed",
        placeholder="选择数据源..."
    )
    if not st.session_state.selected_sources:
        st.session_state.selected_sources = ["arXiv"]

with col_sort:
    sort_options = {
        "relevance": "相关度排序",
        "date_desc": "最新优先",
        "date_asc": "最早优先",
        "citations": "引用量排序",
        "academic_level": "学术等级排序",
    }
    sort_choice = st.selectbox(
        "排序方式",
        list(sort_options.keys()),
        format_func=lambda x: sort_options[x],
        index=list(sort_options.keys()).index(st.session_state.search_sort),
        key="sort_select",
        label_visibility="collapsed"
    )
    if sort_choice != st.session_state.search_sort:
        st.session_state.search_sort = sort_choice

with col_high:
    st.session_state.high_level_only = st.toggle(
        "仅高水平论文", value=st.session_state.high_level_only, key="high_level_toggle"
    )

with col_adv:
    if st.button("⚙️ 高级筛选" if not st.session_state.show_advanced else "▲ 收起筛选",
                  use_container_width=True, key="adv_toggle"):
        st.session_state.show_advanced = not st.session_state.show_advanced
        st.rerun()

# ---- 高级筛选面板 ----
if st.session_state.show_advanced:
    with st.container():
        st.html("""
        <div style="background-color: #ffffff; padding: 20px; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1); margin-bottom: 16px; border: 1px solid #e2e8f0;">
        """)

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            source_type = st.selectbox(
                "论文来源类型",
                ["all", "journal", "conference", "preprint"],
                format_func=lambda x: {"all": "全部类型", "journal": "期刊论文", "conference": "会议论文", "preprint": "预印本"}[x],
                index=["all", "journal", "conference", "preprint"].index(st.session_state.filter_source_type),
                key="filter_source_type_select"
            )
            if source_type != st.session_state.filter_source_type:
                st.session_state.filter_source_type = source_type
                add_active_filter(
                    {"all": "", "journal": "期刊论文", "conference": "会议论文", "preprint": "预印本"}[source_type],
                    "source_type", source_type
                ) if source_type != "all" else clear_filter("source_type")

            academic_level = st.selectbox(
                "学术等级",
                ["all", "top_conference", "top_journal", "ccf_a", "ccf_b", "ccf_c", "other_conference", "other_journal", "preprint"],
                format_func=lambda x: {
                    "all": "全部等级", "top_conference": "顶级会议", "top_journal": "顶级期刊",
                    "ccf_a": "CCF A类", "ccf_b": "CCF B类", "ccf_c": "CCF C类",
                    "other_conference": "其他会议", "other_journal": "其他期刊", "preprint": "arXiv预印本"
                }[x],
                key="filter_academic_level_select"
            )
            if academic_level != st.session_state.filter_academic_level:
                st.session_state.filter_academic_level = academic_level
                label_map = {"top_conference": "顶级会议", "top_journal": "顶级期刊", "ccf_a": "CCF A类",
                             "ccf_b": "CCF B类", "ccf_c": "CCF C类", "other_conference": "其他会议",
                             "other_journal": "其他期刊", "preprint": "arXiv预印本"}
                add_active_filter(label_map.get(academic_level, ""), "academic_level", academic_level) \
                    if academic_level != "all" else clear_filter("academic_level")

        with col2:
            venue_input = st.selectbox(
                "会议/期刊",
                [""] + VENUE_FILTER_OPTIONS,
                format_func=lambda x: f"📌 {x}" if x else "不限会议/期刊",
                key="filter_venue_select"
            )
            if venue_input != st.session_state.filter_venue:
                st.session_state.filter_venue = venue_input
                add_active_filter(venue_input, "venue", venue_input) if venue_input else clear_filter("venue")

            author_input = st.text_input(
                "作者",
                value=st.session_state.filter_author,
                placeholder="输入作者姓名...",
                key="filter_author_input"
            )
            if author_input != st.session_state.filter_author:
                st.session_state.filter_author = author_input
                add_active_filter(f"作者: {author_input}", "author", author_input) if author_input else clear_filter("author")

        with col3:
            year_from = st.number_input(
                "起始年份",
                min_value=1990, max_value=datetime.now().year,
                value=st.session_state.filter_year_from,
                key="filter_year_from_input"
            )
            if year_from != st.session_state.filter_year_from:
                st.session_state.filter_year_from = year_from

            year_to = st.number_input(
                "结束年份",
                min_value=1990, max_value=datetime.now().year,
                value=st.session_state.filter_year_to,
                key="filter_year_to_input"
            )
            if year_to != st.session_state.filter_year_to:
                st.session_state.filter_year_to = year_to

            if year_from != 2020 or year_to != datetime.now().year:
                add_active_filter(f"{year_from}-{year_to}", "year", (year_from, year_to))
            else:
                clear_filter("year")

        with col4:
            st.session_state.filter_has_pdf = st.checkbox("📄 有PDF", value=st.session_state.filter_has_pdf,
                                                           key="filter_has_pdf_cb")
            st.session_state.filter_has_code = st.checkbox("💻 有开源代码", value=st.session_state.filter_has_code,
                                                            key="filter_has_code_cb")
            st.session_state.filter_favorited = st.checkbox("⭐ 已收藏", value=st.session_state.filter_favorited,
                                                             key="filter_favorited_cb")
            st.session_state.filter_in_kb = st.checkbox("📚 已入库", value=st.session_state.filter_in_kb,
                                                         key="filter_in_kb_cb")

        st.html("</div>")

# ---- 活动筛选标签 ----
if st.session_state.active_filters:
    st.html("""
    <div style="display: flex; flex-wrap: wrap; gap: 6px; align-items: center; margin-bottom: 12px;">
        <span style="font-size: 12px; color: #64748b; margin-right: 4px;">已启用筛选:</span>
    """)
    filter_cols = st.columns(min(len(st.session_state.active_filters) + 1, 8))
    for i, f in enumerate(st.session_state.active_filters):
        with filter_cols[i]:
            if st.button(f"✕ {f['label']}", key=f"clear_{f['category']}", type="secondary"):
                clear_filter(f["category"])
                st.rerun()
    if st.session_state.active_filters:
        with filter_cols[len(st.session_state.active_filters)]:
            if st.button("🗑️ 清除全部", key="clear_all_filters", type="secondary"):
                for f in list(st.session_state.active_filters):
                    clear_filter(f["category"])
                st.rerun()
    st.html("</div>")

# ============================================================
# 快捷搜索主题
# ============================================================
with st.expander("💡 快捷搜索主题", expanded=False):
    topic_cols = st.columns(6)
    topics = [
        ("Retrieval-Augmented Generation", "RAG基础"),
        ("Graph RAG", "图RAG"),
        ("Agentic RAG", "智能体RAG"),
        ("Multi-hop RAG", "多跳RAG"),
        ("Adaptive RAG", "自适应RAG"),
        ("RAG Evaluation", "RAG评估"),
        ("Evidence Selection", "证据选择"),
        ("Retrieval Diversity", "检索多样性"),
        ("Query Rewriting", "查询重写"),
        ("Reranking", "重排序"),
        ("Hallucination Mitigation", "幻觉缓解"),
        ("Multimodal RAG", "多模态RAG"),
    ]
    for i, (topic, label) in enumerate(topics):
        col_idx = i % 6
        with topic_cols[col_idx]:
            if st.button(f"📌 {label}", key=f"topic_{topic}", use_container_width=True, type="secondary"):
                st.session_state.search_keyword = topic
                st.session_state.selected_sub_directions = [topic]
                st.session_state.search_loading = True
                st.session_state.search_page = 0
                st.rerun()

# ============================================================
# 搜索结果区域
# ============================================================
if st.session_state.search_loading:
    st.session_state.search_results = None
    st.session_state.search_info = None

    task_id = task_manager.submit_task(
        task_type="paper_search",
        func=process_paper_search,
        keyword=st.session_state.search_keyword,
        selected_sub_directions=st.session_state.selected_sub_directions,
        selected_sources=st.session_state.selected_sources,
        filter_venue=st.session_state.filter_venue,
        filter_academic_level=st.session_state.filter_academic_level,
        filter_year_from=st.session_state.filter_year_from,
        filter_year_to=st.session_state.filter_year_to,
        filter_author=st.session_state.filter_author,
        filter_source_type=st.session_state.filter_source_type,
        rag_only=st.session_state.rag_only,
        high_level_only=st.session_state.high_level_only,
        search_sort=st.session_state.search_sort
    )

    st.session_state.search_task_id = task_id
    st.session_state.search_loading = False
    st.rerun()

if st.session_state.search_task_id and st.session_state.search_results is None:
    st.html("""
    <div style="text-align: center; padding: 60px 20px;">
        <div class="typing-indicator" style="margin: 0 auto;">
            <div class="typing-dot"></div>
            <div class="typing-dot"></div>
            <div class="typing-dot"></div>
        </div>
        <div style="font-size: 14px; color: #6366f1; margin-top: 16px; font-weight: 600;">🔍 正在后台搜索论文...</div>
        <div style="font-size: 12px; color: #94a3b8; margin-top: 8px;">正在从多数据源检索，请稍候...</div>
        <div style="font-size: 11px; color: #cbd5e1; margin-top: 4px;">您可以切换到其他页面继续操作，搜索完成后会自动更新</div>
    </div>
    """)
elif st.session_state.search_results is not None:
    results = st.session_state.search_results
    search_info = st.session_state.search_info or {}

    st.markdown("---")

    if not results:
        # 空状态：有意义的引导
        active_filters_count = len(st.session_state.active_filters)
        guidance_parts = []

        if st.session_state.high_level_only:
            guidance_parts.append("- 关闭「仅高水平论文」开关，扩大搜索范围")
        if st.session_state.filter_academic_level != "all":
            guidance_parts.append("- 将学术等级改为「全部等级」")
        if st.session_state.filter_venue:
            guidance_parts.append("- 清除会议/期刊筛选条件")
        if st.session_state.filter_year_from != 2020 or st.session_state.filter_year_to != datetime.now().year:
            guidance_parts.append("- 扩大年份范围")
        if st.session_state.selected_sub_directions:
            guidance_parts.append("- 减少RAG子方向选择，或选择更广泛的方向")
        if st.session_state.filter_source_type != "all":
            guidance_parts.append("- 将来源类型改为「全部类型」")
        if st.session_state.filter_author:
            guidance_parts.append("- 清除作者筛选")
        if not st.session_state.selected_sources or len(st.session_state.selected_sources) < 2:
            guidance_parts.append("- 添加更多数据源（Semantic Scholar、Crossref、OpenAlex）")

        if not guidance_parts:
            guidance_parts.append("- 尝试更通用的关键词，如 `retrieval augmented generation`")
            guidance_parts.append("- 确保关键词与RAG领域相关")
            guidance_parts.append("- 添加更多数据源扩大搜索范围")

        render_empty_state(
            "🔍", "未找到符合条件的论文",
            f"关键词「{search_info.get('keyword', '')}」在当前筛选条件下未找到结果。\n\n"
            "💡 **建议放宽以下筛选条件：**\n" + "\n".join(guidance_parts)
        )
    else:
        # 分页
        total_pages = max(1, (len(results) + PAGE_SIZE - 1) // PAGE_SIZE)
        if st.session_state.search_page >= total_pages:
            st.session_state.search_page = 0
        start_idx = st.session_state.search_page * PAGE_SIZE
        end_idx = min(start_idx + PAGE_SIZE, len(results))
        page_results = results[start_idx:end_idx]

        # 统计
        db_for_count = SessionLocal()
        try:
            saved_ids_in_db = {p.arxiv_id for p in get_papers(db_for_count, limit=10000) if p.arxiv_id}
        finally:
            db_for_count.close()

        unsaved_count = sum(1 for p in results if p.get("arxiv_id", "") not in saved_ids_in_db)
        saved_count = len(results) - unsaved_count
        high_level_count = sum(1 for p in results if is_high_level(p.get("academic_level", "")))

        # 结果头部
        sources_display = " + ".join(st.session_state.selected_sources)
        st.html(f"""
        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px; padding: 16px 20px; background: linear-gradient(135deg, #6366f1 0%, #4f46e5 100%); border-radius: 12px; color: white;">
            <div>
                <div style="font-size: 18px; font-weight: 700;">📋 搜索结果</div>
                <div style="font-size: 13px; opacity: 0.85; margin-top: 4px;">
                    关键词「{search_info.get('keyword', '')}」 · 数据源: {sources_display}
                </div>
            </div>
            <div style="display: flex; gap: 12px; align-items: center;">
                <div style="text-align: center; background: rgba(255,255,255,0.2); padding: 8px 16px; border-radius: 10px;">
                    <div style="font-size: 24px; font-weight: 800;">{len(results)}</div>
                    <div style="font-size: 11px; opacity: 0.8;">总结果</div>
                </div>
                <div style="text-align: center; background: rgba(255,255,255,0.2); padding: 8px 16px; border-radius: 10px;">
                    <div style="font-size: 24px; font-weight: 800;">{saved_count}</div>
                    <div style="font-size: 11px; opacity: 0.8;">已入库</div>
                </div>
                <div style="text-align: center; background: rgba(255,255,255,0.2); padding: 8px 16px; border-radius: 10px;">
                    <div style="font-size: 24px; font-weight: 800;">{high_level_count}</div>
                    <div style="font-size: 11px; opacity: 0.8;">高水平论文</div>
                </div>
                <div style="text-align: right;">
                    <div style="font-size: 12px; opacity: 0.7;">搜索时间</div>
                    <div style="font-size: 14px; font-weight: 600;">{search_info.get('time', '')}</div>
                </div>
            </div>
        </div>
        """)

        # 操作栏
        col_page_info, col_batch, col_research = st.columns([1.5, 1, 0.8])
        with col_page_info:
            st.html(f"""
            <div style="display: flex; align-items: center; justify-content: center; height: 100%;">
                <span style="font-size: 13px; color: #64748b; font-weight: 500;">
                    第 {start_idx + 1}-{end_idx} / 共 {len(results)} 篇
                </span>
            </div>
            """)
        with col_batch:
            if unsaved_count > 0:
                if st.button(f"📥 批量保存全部（{unsaved_count}篇）", type="primary", use_container_width=True,
                             disabled=st.session_state.batch_saving, key="batch_save_all"):
                    st.session_state.batch_saving = True
                    st.rerun()
            else:
                st.html("""
                <div style="display: flex; align-items: center; justify-content: center; height: 100%;">
                    <span style="background: #d1fae5; color: #065f46; padding: 6px 14px; border-radius: 20px; font-size: 13px; font-weight: 600;">✅ 全部已入库</span>
                </div>
                """)
        with col_research:
            if st.button("🔄 重新搜索", type="secondary", use_container_width=True, key="research_btn"):
                st.session_state.search_loading = True
                st.session_state.search_page = 0
                st.rerun()

        # 分页导航
        if total_pages > 1:
            col_prev, col_page_btns, col_next = st.columns([1, 3, 1])
            with col_prev:
                if st.button("◀ 上一页", disabled=st.session_state.search_page == 0, use_container_width=True,
                             key="prev_page"):
                    st.session_state.search_page = max(0, st.session_state.search_page - 1)
                    st.rerun()
            with col_page_btns:
                page_btn_cols = st.columns(min(total_pages, 10))
                for i in range(min(total_pages, 10)):
                    with page_btn_cols[i]:
                        if i == st.session_state.search_page:
                            st.button(str(i + 1), key=f"page_{i}", type="primary", use_container_width=True, disabled=True)
                        else:
                            if st.button(str(i + 1), key=f"page_{i}", type="secondary", use_container_width=True):
                                st.session_state.search_page = i
                                st.rerun()
            with col_next:
                if st.button("下一页 ▶", disabled=st.session_state.search_page >= total_pages - 1,
                             use_container_width=True, key="next_page"):
                    st.session_state.search_page = min(total_pages - 1, st.session_state.search_page + 1)
                    st.rerun()

        # 批量保存进度
        if st.session_state.batch_saving:
            db_batch = SessionLocal()
            try:
                saved_count_batch = 0
                failed_count = 0
                papers_to_save = [p for p in results if p.get("arxiv_id", "") not in saved_ids_in_db]
                total_to_save = len(papers_to_save)

                if total_to_save > 0:
                    progress_bar = st.progress(0, text=f"正在保存论文... 0/{total_to_save}")
                    for idx, paper in enumerate(papers_to_save):
                        try:
                            create_paper_from_arxiv(db_batch, paper)
                            st.session_state.saved_papers_set.add(paper.get("arxiv_id", ""))
                            saved_count_batch += 1
                        except Exception:
                            failed_count += 1
                        progress = (idx + 1) / total_to_save
                        progress_bar.progress(progress, text=f"正在保存论文... {idx + 1}/{total_to_save}")
                        time.sleep(0.03)
                    progress_bar.empty()
                    if saved_count_batch > 0:
                        st.success(f"✅ 成功保存 {saved_count_batch} 篇论文" + (f"，{failed_count} 篇失败" if failed_count > 0 else ""))
                else:
                    st.info("所有论文已保存")
            finally:
                db_batch.close()
                st.session_state.batch_saving = False
                st.rerun()

        # ============================================================
        # 论文卡片列表
        # ============================================================
        db = SessionLocal()
        try:
            for idx, paper in enumerate(page_results):
                global_idx = start_idx + idx + 1
                arxiv_id = paper.get("arxiv_id", "")
                existing = arxiv_id in st.session_state.saved_papers_set or \
                    (arxiv_id and get_paper_by_arxiv_id(db, arxiv_id) is not None)

                title = paper.get("title", "无标题")
                authors = paper.get("authors", "")[:150]
                abstract = paper.get("abstract", "")[:400]
                if len(paper.get("abstract", "")) > 400:
                    abstract += "..."
                year = paper.get("year", "")
                submitted_date = (paper.get("submitted_date", "") or "")[:10]
                venue = paper.get("venue", "") or paper.get("journal", "") or paper.get("journal_ref", "")
                source = paper.get("source", "未知")
                source_type = paper.get("source_type", "")
                citation_count = paper.get("citation_count", 0) or 0
                doi = paper.get("doi", "")
                pdf_url = paper.get("pdf_url", "")
                paper_url = paper.get("paper_url", "")
                academic_level = paper.get("academic_level", "unknown")
                academic_label = paper.get("academic_label", "未分类")
                rag_directions = paper.get("rag_directions", []) or []
                rag_score = paper.get("rag_score", 0)

                # 来源类型标签
                src_type_label = {"journal": "期刊", "conference": "会议", "preprint": "预印本", "unknown": "未知"}.get(source_type, source_type)
                src_type_tag = f'<span class="tag tag-info">{src_type_label}</span>'

                # 学术等级徽章
                level_badge = get_academic_level_badge(academic_level, academic_label)

                # 数据源标签
                source_colors = {"arXiv": "tag-secondary", "Semantic Scholar": "tag-info",
                                 "Crossref": "tag-warning", "OpenAlex": "tag-success"}
                source_tag = f'<span class="tag {source_colors.get(source, "tag-secondary")}">{source}</span>'

                # 入库状态
                if existing:
                    status_tag = '<span class="tag tag-success">✓ 已入库</span>'
                else:
                    status_tag = '<span class="tag tag-secondary">未入库</span>'

                # RAG 子方向标签
                rag_tags = ""
                for d in rag_directions[:3]:
                    rag_tags += f'<span class="tag tag-primary">{d}</span>'

                # 引用量
                citation_display = f"📊 引用 {citation_count}" if citation_count > 0 else ""

                st.html(f"""
                <div class="paper-card" style="margin-bottom: 12px;">
                    <div class="paper-card-header">
                        <div style="flex: 1;">
                            <div style="display: flex; align-items: baseline; gap: 8px; margin-bottom: 4px;">
                                <span style="font-size: 12px; color: #94a3b8; font-weight: 600; min-width: 24px;">#{global_idx}</span>
                                <h3 class="paper-card-title" style="margin: 0;">{title}</h3>
                            </div>
                            <p class="paper-card-meta" style="margin-bottom: 4px;">{authors}</p>
                            <div style="display: flex; flex-wrap: wrap; gap: 6px; align-items: center; margin-bottom: 4px;">
                                <span style="font-size: 12px; color: #94a3b8;">📅 {submitted_date or year}</span>
                                {f'<span style="font-size: 12px; color: #94a3b8;">📌 {venue[:60]}</span>' if venue else ''}
                                {f'<span style="font-size: 12px; color: #94a3b8;">{citation_display}</span>' if citation_display else ''}
                            </div>
                            <div style="display: flex; flex-wrap: wrap; gap: 4px; margin-top: 4px;">
                                {src_type_tag} {source_tag} {status_tag} {level_badge}
                                {rag_tags}
                            </div>
                        </div>
                    </div>
                    <p style="font-size: 14px; color: #475569; line-height: 1.6; margin-bottom: 12px;">
                        {abstract}
                    </p>
                    <div style="display: flex; align-items: center; gap: 8px; flex-wrap: wrap;">
                        {f'<a href="{paper_url}" target="_blank" style="text-decoration: none; font-size: 12px; color: #6366f1; padding: 6px 12px; border: 1px solid #e2e8f0; border-radius: 6px;">🔗 原文</a>' if paper_url else ''}
                        {f'<a href="{pdf_url}" target="_blank" style="text-decoration: none; font-size: 12px; color: #6366f1; padding: 6px 12px; border: 1px solid #e2e8f0; border-radius: 6px;">📄 PDF</a>' if pdf_url else ''}
                        {f'<span style="font-size: 12px; color: #94a3b8;">DOI: {doi}</span>' if doi else ''}
                    </div>
                </div>
                """)

                # 操作按钮行
                col_act1, col_act2, col_act3 = st.columns([1, 1, 1])
                with col_act1:
                    with st.expander(f"📖 #{global_idx} 查看详情", expanded=False):
                        st.markdown(f"**标题:** {title}")
                        st.markdown(f"**作者:** {paper.get('authors', '')}")
                        st.markdown(f"**摘要:** {paper.get('abstract', '')}")
                        if venue:
                            st.markdown(f"**发表信息:** {venue}")
                        if doi:
                            st.markdown(f"**DOI:** {doi}")
                        if rag_directions:
                            st.markdown(f"**RAG子方向:** {', '.join(rag_directions)}")
                        st.markdown(f"**相关度:** {rag_score}/10")
                        st.markdown(f"**学术等级:** {academic_label}")
                        if paper.get("categories"):
                            st.markdown(f"**分类:** {paper.get('categories')}")
                        if paper.get("comments"):
                            st.markdown(f"**备注:** {paper.get('comments')}")

                with col_act2:
                    if not existing:
                        save_key = f"save_{global_idx}_{arxiv_id.replace('/', '_').replace('.', '_')[:20]}" if arxiv_id else f"save_{global_idx}"
                        if st.button(f"📥 保存到数据库", key=save_key, type="secondary", use_container_width=True):
                            with st.spinner("正在保存论文..."):
                                try:
                                    create_paper_from_arxiv(db, paper)
                                    st.session_state.saved_papers_set.add(arxiv_id)
                                    st.success("✅ 论文已保存")
                                    time.sleep(0.3)
                                    st.rerun()
                                except Exception as e:
                                    st.error(f"保存失败: {str(e)}")

                with col_act3:
                    fav_key = f"fav_{global_idx}"
                    is_fav = arxiv_id in st.session_state.favorited_papers if arxiv_id else False
                    if is_fav:
                        if st.button("⭐ 已收藏", key=fav_key, use_container_width=True, type="primary"):
                            st.session_state.favorited_papers.discard(arxiv_id)
                            st.rerun()
                    else:
                        if st.button("☆ 收藏", key=fav_key, use_container_width=True):
                            if arxiv_id:
                                st.session_state.favorited_papers.add(arxiv_id)
                            st.rerun()
        finally:
            db.close()

        # 底部分页
        if total_pages > 1:
            col_prev2, _, col_next2 = st.columns([1, 3, 1])
            with col_prev2:
                if st.button("◀ 上一页", disabled=st.session_state.search_page == 0, use_container_width=True,
                             key="prev_page2"):
                    st.session_state.search_page = max(0, st.session_state.search_page - 1)
                    st.rerun()
            with col_next2:
                if st.button("下一页 ▶", disabled=st.session_state.search_page >= total_pages - 1,
                             use_container_width=True, key="next_page2"):
                    st.session_state.search_page = min(total_pages - 1, st.session_state.search_page + 1)
                    st.rerun()

        st.markdown("---")
        if st.button("🗑️ 清空搜索结果", use_container_width=True, key="clear_results"):
            st.session_state.search_results = None
            st.session_state.search_info = None
            st.session_state.search_page = 0
            st.rerun()

elif not st.session_state.search_loading:
    # 初始空状态
    st.markdown("---")
    st.html("""
    <div style="text-align: center; padding: 60px 20px; max-width: 600px; margin: 0 auto;">
        <div style="font-size: 64px; margin-bottom: 20px;">🔍</div>
        <div style="font-size: 20px; font-weight: 600; color: #1e293b; margin-bottom: 12px;">开始搜索RAG领域论文</div>
        <div style="font-size: 14px; color: #64748b; line-height: 1.8; margin-bottom: 24px;">
            输入关键词，选择RAG子方向和数据源，点击「搜索」按钮开始检索。<br>
            系统将自动从多数据源检索论文，识别RAG相关性，并分类学术等级。
        </div>
        <div style="background-color: #f8fafc; border-radius: 10px; padding: 16px 20px; text-align: left; display: inline-block;">
            <div style="font-size: 13px; font-weight: 600; color: #475569; margin-bottom: 10px;">💡 搜索提示</div>
            <div style="font-size: 12px; color: #64748b; line-height: 1.8;">
                🔹 使用英文关键词搜索，如 `retrieval augmented generation`<br>
                🔹 点击RAG子方向标签，聚焦特定研究方向<br>
                🔹 添加多个数据源获取更全面的结果<br>
                🔹 使用高级筛选按会议、期刊、年份精确定位
            </div>
        </div>
    </div>
    """)


# ============================================================
# 后台任务进度轮询
# ============================================================
@st.fragment(run_every="3s")
def poll_search_task():
    task_id = st.session_state.get("search_task_id")
    if not task_id or st.session_state.get("search_results") is not None:
        return

    status = task_manager.get_task_status(task_id)
    if status and status["status"] in ("success", "failed"):
        result = status.get("result", {})
        
        if result.get("status") == "success":
            st.session_state.search_results = result.get("results", [])
            st.session_state.search_info = result.get("search_info", {})
        else:
            st.session_state.search_results = None
            st.session_state.search_info = {"error": result.get("error", "搜索失败")}
        
        st.session_state.search_task_id = None
        st.rerun()


poll_search_task()