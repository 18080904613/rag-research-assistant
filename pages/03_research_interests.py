import streamlit as st
import json
from datetime import datetime
from database.session import SessionLocal
from database.crud import (
    get_user_interests,
    create_user_interest,
    update_user_interest,
    delete_user_interest,
    delete_all_user_interests
)
from database.models import UserInterest
from common.navigation import render_sidebar
from common.ui_components import (
    load_custom_css, render_page_header,
    render_empty_state, render_info_box, render_page_guide
)

st.set_page_config(page_title="研究兴趣设置", layout="wide")

load_custom_css()
render_sidebar()

render_page_header(
    "🎯 研究兴趣设置",
    "管理您的研究兴趣方向和权重，系统将基于这些信息推荐相关论文"
)

render_page_guide("操作指南", [
    "通过「添加兴趣」输入框或推荐主题标签快速添加研究方向",
    "通过滑块或快捷按钮为每个兴趣方向设置权重（0.1~1.0）",
    "权重越高，推荐优先级越高，系统将综合所有兴趣方向进行推荐",
    "可随时调整权重或删除不再需要的研究兴趣方向",
])

db = SessionLocal()

try:
    interests = get_user_interests(db)

    # ---- 研究画像概览 ----
    if interests:
        max_weight_interest = max(interests, key=lambda i: i.weight)
        total_weight = sum(float(i.weight) for i in interests)
        avg_weight = total_weight / len(interests)

        interest_names_list = [i.name for i in interests]
        interest_names_display = "、".join(interest_names_list[:5])
        if len(interest_names_list) > 5:
            interest_names_display += f" 等{len(interests)}个方向"

        st.html(f"""
        <div style="background: linear-gradient(135deg, #6366f1 0%, #8b5cf6 100%); padding: 28px 32px; border-radius: 16px; margin-bottom: 24px; box-shadow: 0 8px 20px rgba(99,102,241,0.25); color: white;">
            <div style="display: flex; align-items: center; gap: 20px;">
                <div style="font-size: 56px; opacity: 0.9;">🎯</div>
                <div style="flex: 1;">
                    <div style="font-size: 22px; font-weight: 700; margin-bottom: 8px;">研究画像</div>
                    <div style="font-size: 14px; opacity: 0.9; margin-bottom: 12px; line-height: 1.6;">
                        {interest_names_display}
                    </div>
                    <div style="display: flex; gap: 24px;">
                        <div>
                            <div style="font-size: 24px; font-weight: 800;">{len(interests)}</div>
                            <div style="font-size: 12px; opacity: 0.8;">研究方向</div>
                        </div>
                        <div>
                            <div style="font-size: 24px; font-weight: 800;">{avg_weight:.1f}</div>
                            <div style="font-size: 12px; opacity: 0.8;">平均权重</div>
                        </div>
                        <div>
                            <div style="font-size: 24px; font-weight: 800;">{max_weight_interest.name[:12]}</div>
                            <div style="font-size: 12px; opacity: 0.8;">最高权重 ({max_weight_interest.weight:.1f})</div>
                        </div>
                    </div>
                </div>
            </div>
        </div>
        """)
    else:
        st.html("""
        <div style="background: linear-gradient(135deg, #eff6ff, #f0f9ff); border: 2px dashed #bfdbfe; padding: 32px 24px; border-radius: 16px; margin-bottom: 24px; text-align: center;">
            <div style="font-size: 56px; margin-bottom: 12px;">🎯</div>
            <div style="font-size: 18px; font-weight: 600; color: #1e40af; margin-bottom: 8px;">尚未设置研究兴趣</div>
            <div style="font-size: 14px; color: #475569;">设置研究兴趣后，系统将基于这些信息为您推荐相关论文</div>
        </div>
        """)

    # ---- 权重分布可视化 ----
    if interests:
        st.html("""
        <div style="font-size: 14px; font-weight: 600; color: #1e293b; margin-bottom: 12px;">📈 权重分布</div>
        """)

        bar_colors = ["#6366f1", "#8b5cf6", "#a855f7", "#d946ef", "#ec4899",
                      "#f43f5e", "#ef4444", "#f97316", "#eab308", "#22c55e"]

        for i, interest in enumerate(interests):
            weight_val = float(interest.weight)
            color = bar_colors[i % len(bar_colors)]
            # 权重等级
            if weight_val >= 0.8:
                level = "高优先级"
                level_color = "#10b981"
            elif weight_val >= 0.5:
                level = "中优先级"
                level_color = "#f59e0b"
            else:
                level = "低优先级"
                level_color = "#94a3b8"

            st.html(f"""
            <div style="display: flex; align-items: center; margin-bottom: 8px; padding: 8px 12px; background: #ffffff; border-radius: 8px; border: 1px solid #e2e8f0;">
                <div style="width: 150px; font-size: 13px; font-weight: 500; color: #1e293b; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;" title="{interest.name}">{interest.name}</div>
                <div style="flex: 1; height: 16px; background-color: #e2e8f0; border-radius: 8px; overflow: hidden; margin: 0 12px;">
                    <div style="height: 100%; width: {weight_val * 100}%; background: linear-gradient(90deg, {color}, {color}dd); border-radius: 8px; transition: width 0.3s ease;"></div>
                </div>
                <div style="width: 42px; font-size: 13px; font-weight: 700; color: {color}; text-align: right;">{weight_val:.1f}</div>
                <div style="width: 70px; text-align: right;">
                    <span style="font-size: 11px; color: {level_color}; background: {level_color}15; padding: 2px 8px; border-radius: 10px; font-weight: 500;">{level}</span>
                </div>
            </div>
            """)

        st.html("</div>")

    # ---- 添加新兴趣 ----
    st.markdown("---")
    st.html("""
    <div style="font-size: 14px; font-weight: 600; color: #1e293b; margin-bottom: 12px;">➕ 添加研究兴趣</div>
    """)

    col_add, col_default = st.columns([2, 1])

    with col_default:
        default_interests = [
            "Multi-hop RAG", "Evidence Selection", "Retrieval Diversity",
            "Graph RAG", "Adaptive RAG", "RAG Evaluation",
            "Long Context RAG", "Multi-modal RAG"
        ]

        st.html("""
        <div style="background-color: #ffffff; padding: 20px; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1);">
            <div style="font-size: 13px; font-weight: 600; color: #1e293b; margin-bottom: 4px;">✨ 推荐RAG研究主题</div>
            <div style="font-size: 12px; color: #94a3b8; margin-bottom: 12px;">点击标签快速填入输入框</div>
        """)

        tag_cols = st.columns(2)
        for i, interest in enumerate(default_interests):
            col_idx = i % 2
            with tag_cols[col_idx]:
                if st.button(
                    interest,
                    key=f"tag_{interest}",
                    use_container_width=True,
                    type="secondary",
                    help=f"点击将「{interest}」填入输入框"
                ):
                    st.session_state['new_interest_input'] = interest

        st.html("</div>")

    with col_add:
        st.html("""
        <div style="background-color: #ffffff; padding: 20px; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1);">
            <div style="font-size: 13px; font-weight: 600; color: #1e293b; margin-bottom: 4px;">📝 自定义兴趣</div>
            <div style="font-size: 12px; color: #94a3b8; margin-bottom: 12px;">输入研究兴趣名称并设置初始权重</div>
        """)

        new_interest_name = st.text_input(
            "添加新的研究兴趣",
            key="new_interest_input",
            placeholder="输入研究兴趣名称，例如: Multi-hop RAG",
            label_visibility="collapsed"
        )

        col_weight_input, col_add_btn = st.columns([1, 1])
        with col_weight_input:
            default_weight = st.slider(
                "初始权重",
                min_value=0.1, max_value=1.0, value=0.7, step=0.1,
                key="new_interest_weight",
                label_visibility="collapsed"
            )
        with col_add_btn:
            if new_interest_name:
                if st.button("➕ 添加", type="primary", use_container_width=True):
                    existing_names = {i.name.lower() for i in interests}
                    if new_interest_name.strip().lower() in existing_names:
                        render_info_box("添加失败", f"研究兴趣「{new_interest_name}」已存在，请勿重复添加", "warning")
                    else:
                        create_user_interest(db, new_interest_name.strip(), weight=default_weight)
                        render_info_box("添加成功", f"已添加研究兴趣: {new_interest_name} (权重: {default_weight})", "success")
                        st.rerun()
            else:
                st.button("➕ 添加", disabled=True, use_container_width=True, type="secondary")

        # 快捷权重设置
        st.caption("快捷权重:")
        col_w1, col_w2, col_w3, col_w4 = st.columns(4)
        with col_w1:
            if st.button("🔴 高 (1.0)", key="w_high", use_container_width=True, type="secondary"):
                st.session_state.new_interest_weight_val = 1.0
        with col_w2:
            if st.button("🟡 中 (0.7)", key="w_med", use_container_width=True, type="secondary"):
                st.session_state.new_interest_weight_val = 0.7
        with col_w3:
            if st.button("🟢 低 (0.4)", key="w_low", use_container_width=True, type="secondary"):
                st.session_state.new_interest_weight_val = 0.4
        with col_w4:
            if st.button("⚪ 最低 (0.1)", key="w_min", use_container_width=True, type="secondary"):
                st.session_state.new_interest_weight_val = 0.1

        st.html("</div>")

    # ---- 已设置的研究兴趣 ----
    st.markdown("---")
    st.html("""
    <div style="font-size: 14px; font-weight: 600; color: #1e293b; margin-bottom: 12px;">📋 已设置的研究兴趣</div>
    """)

    if interests:
        # 批量操作
        col_export, col_import, _ = st.columns([1, 1, 3])
        with col_export:
            export_data = [{"name": i.name, "weight": float(i.weight), "created_at": i.created_at.strftime("%Y-%m-%d")} for i in interests]
            export_json = json.dumps(export_data, ensure_ascii=False, indent=2)
            st.download_button(
                "📥 导出兴趣配置",
                export_json,
                file_name=f"research_interests_{datetime.now().strftime('%Y%m%d')}.json",
                mime="application/json",
                use_container_width=True,
                key="export_interests"
            )
        with col_import:
            uploaded = st.file_uploader("📤 导入配置", type=["json"], key="import_interests", label_visibility="collapsed")
            if uploaded:
                try:
                    import_data = json.loads(uploaded.read())
                    imported_count = 0
                    existing_names = {i.name.lower() for i in interests}
                    for item in import_data:
                        name = item.get("name", "").strip()
                        if name and name.lower() not in existing_names:
                            weight = float(item.get("weight", 0.7))
                            create_user_interest(db, name, weight=max(0.1, min(1.0, weight)))
                            imported_count += 1
                    if imported_count > 0:
                        render_info_box("导入成功", f"已导入 {imported_count} 个研究兴趣", "success")
                        st.rerun()
                    else:
                        render_info_box("导入完成", "所有兴趣已存在，未添加新项目", "info")
                except Exception as e:
                    render_info_box("导入失败", f"文件格式错误: {str(e)}", "error")

        for interest in interests:
            with st.container():
                col_info, col_weight, col_actions = st.columns([2.5, 1.5, 1])

                with col_info:
                    st.html(f"""
                    <div style="padding: 8px 0;">
                        <div style="display: flex; align-items: center; gap: 10px;">
                            <span style="font-size: 20px;">🎯</span>
                            <div>
                                <div style="font-size: 15px; font-weight: 600; color: #1e293b;">{interest.name}</div>
                                <div style="font-size: 12px; color: #94a3b8;">创建于 {interest.created_at.strftime('%Y-%m-%d %H:%M')}</div>
                            </div>
                        </div>
                    </div>
                    """)

                with col_weight:
                    new_weight = st.slider(
                        "权重",
                        min_value=0.1,
                        max_value=1.0,
                        value=float(interest.weight),
                        step=0.1,
                        key=f"weight_{interest.id}",
                        label_visibility="visible"
                    )

                with col_actions:
                    col_upd, col_del = st.columns(2)
                    with col_upd:
                        if new_weight != float(interest.weight):
                            if st.button("💾 保存", key=f"update_{interest.id}", use_container_width=True, type="primary"):
                                update_user_interest(db, interest.id, {"weight": new_weight})
                                render_info_box("更新成功", f"研究兴趣「{interest.name}」权重已更新为 {new_weight}", "success")
                                st.rerun()
                        else:
                            st.button("💾 保存", key=f"update_{interest.id}", disabled=True, use_container_width=True)
                    with col_del:
                        confirm_key = f"confirm_delete_{interest.id}"
                        is_confirming = st.session_state.get(confirm_key, False)
                        if is_confirming:
                            if st.button("⚠️ 确认删除", key=f"del_{interest.id}", use_container_width=True, type="primary"):
                                delete_user_interest(db, interest.id)
                                st.session_state.pop(confirm_key, None)
                                render_info_box("删除成功", f"已删除研究兴趣: {interest.name}", "success")
                                st.rerun()
                        else:
                            if st.button("🗑️ 删除", key=f"delbtn_{interest.id}", use_container_width=True):
                                st.session_state[confirm_key] = True
                                st.rerun()

                # 删除确认提示
                if st.session_state.get(f"confirm_delete_{interest.id}", False):
                    st.html(f"""
                    <div style="background-color: #fef2f2; border: 2px solid #ef4444; border-radius: 10px; padding: 14px 16px; margin-top: 8px; margin-bottom: 8px;">
                        <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 4px;">
                            <span style="font-size: 16px;">⚠️</span>
                            <span style="font-size: 14px; font-weight: 600; color: #991b1b;">确认删除「{interest.name}」</span>
                        </div>
                        <div style="font-size: 12px; color: #b91c1c;">此操作不可撤销，该兴趣方向将从推荐系统中移除</div>
                    </div>
                    """)

                st.markdown("---")

        # ---- 危险区域 ----
        st.html("""
        <div style="background-color: #fef2f2; border: 2px solid #fecaca; border-radius: 12px; padding: 20px; margin-top: 16px;">
            <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 8px;">
                <span style="font-size: 18px;">⚠️</span>
                <span style="font-size: 15px; font-weight: 600; color: #991b1b;">危险区域</span>
            </div>
            <div style="font-size: 13px; color: #b91c1c; margin-bottom: 12px;">以下操作将删除所有研究兴趣数据，且不可恢复</div>
        """)

        is_confirming_all = st.session_state.get("confirm_delete_all", False)
        if is_confirming_all:
            col_confirm, col_cancel = st.columns(2)
            with col_confirm:
                if st.button("⚠️ 确认全部删除", key="confirm_all_delete_btn", type="primary", use_container_width=True):
                    delete_all_user_interests(db)
                    st.session_state["confirm_delete_all"] = False
                    render_info_box("删除成功", "已删除所有研究兴趣", "success")
                    st.rerun()
            with col_cancel:
                if st.button("取消", key="cancel_all_delete_btn", use_container_width=True):
                    st.session_state["confirm_delete_all"] = False
                    st.rerun()
        else:
            if st.button("🗑️ 全部删除（共 {} 个）".format(len(interests)), key="delete_all_btn", use_container_width=True):
                st.session_state["confirm_delete_all"] = True
                st.rerun()

        st.html("</div>")

    else:
        render_empty_state(
            "🎯", "暂无研究兴趣",
            "请添加您的研究兴趣方向，系统将基于这些信息为您推荐相关论文。\n\n"
            "💡 **提示：**\n"
            "- 点击右侧推荐主题标签快速添加\n"
            "- 或在输入框中输入自定义研究兴趣\n"
            "- 设置权重（0.1~1.0）来控制推荐优先级"
        )

finally:
    db.close()