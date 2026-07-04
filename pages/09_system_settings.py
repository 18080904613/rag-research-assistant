import streamlit as st
import os
import sys
import platform
import shutil
from datetime import datetime
from database.session import SessionLocal
from database.crud import initialize_database, get_system_settings, update_system_settings, get_paper_count
from services.ollama_service import ollama_service
from services.arxiv_service import arxiv_service
from rag.vector_store import vector_store
from services.config import config
from common.navigation import render_sidebar
from common.ui_components import (
    load_custom_css, render_page_header, render_empty_state, render_info_box, render_page_guide
)

st.set_page_config(page_title="系统设置", layout="wide")
load_custom_css()

render_sidebar()

render_page_header(
    "⚙️ 系统设置",
    "管理系统配置和检查各服务状态，确保系统正常运行"
)

render_page_guide(
    "操作指南",
    [
        "查看各服务状态卡片，了解 Ollama、ChromaDB、arXiv 等核心服务的运行情况",
        "在模型配置和 RAG 参数区域调整系统参数，修改后点击「保存配置」生效",
        "使用高级操作区域的工具进行数据库初始化、索引清理、数据库备份等维护操作",
    ]
)

# ---- 服务状态检测 ----
ollama_status = ollama_service.check_connection()
arxiv_connected = arxiv_service.check_connection()

db = SessionLocal()
paper_count = get_paper_count(db)
doc_count = vector_store.get_document_count()
db.close()

# ---- 一键检测所有服务 ----
col_check, col_space = st.columns([2, 3])
with col_check:
    if st.button("🔍 一键检测所有服务", use_container_width=True, type="primary"):
        with st.spinner("正在检测所有服务..."):
            status_results = []
            # 检测 Ollama
            try:
                ollama_ok = ollama_service.check_connection()
                if ollama_ok.get("connected"):
                    models = ollama_service.get_installed_models()
                    status_results.append(("✅", "Ollama", f"已连接，{len(models)} 个模型已安装"))
                else:
                    status_results.append(("❌", "Ollama", f"未连接: {ollama_ok.get('error', '未知错误')}"))
            except Exception as e:
                status_results.append(("❌", "Ollama", f"检测失败: {str(e)}"))
            # 检测 arXiv
            try:
                arxiv_ok = arxiv_service.check_connection()
                if arxiv_ok:
                    status_results.append(("✅", "arXiv", "API 可正常访问"))
                else:
                    status_results.append(("❌", "arXiv", "API 无法访问，请检查网络"))
            except Exception as e:
                status_results.append(("❌", "arXiv", f"检测失败: {str(e)}"))
            # 检测 ChromaDB
            try:
                vc_count = vector_store.get_document_count()
                status_results.append(("✅", "ChromaDB", f"运行正常，{vc_count} 个文本块"))
            except Exception as e:
                status_results.append(("❌", "ChromaDB", f"检测失败: {str(e)}"))
            # 检测数据库
            try:
                db2 = SessionLocal()
                try:
                    pc = get_paper_count(db2)
                    status_results.append(("✅", "SQLite", f"运行正常，{pc} 篇论文"))
                finally:
                    db2.close()
            except Exception as e:
                status_results.append(("❌", "SQLite", f"检测失败: {str(e)}"))

        # 显示检测结果
        st.markdown("---")
        st.markdown("##### 📋 检测结果")
        for icon, name, detail in status_results:
            bg_color = "#f0fdf4" if icon == "✅" else "#fef2f2"
            border_color = "#10b981" if icon == "✅" else "#ef4444"
            st.html(f"""
            <div style="background-color: {bg_color}; padding: 10px 14px; border-radius: 8px; border-left: 4px solid {border_color}; margin-bottom: 8px;">
                <span style="font-weight: 600;">{icon} {name}</span>
                <span style="color: #64748b; margin-left: 8px; font-size: 13px;">{detail}</span>
            </div>
            """)
        st.markdown("---")

# ---- 服务状态卡片 ----
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.html(f"""
    <div style="background-color: #ffffff; padding: 20px; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1);">
        <div style="display: flex; align-items: center; gap: 12px;">
            <div style="width: 40px; height: 40px; background: linear-gradient(135deg, #6366f1 0%, #4f46e5 100%); border-radius: 10px; display: flex; align-items: center; justify-content: center; font-size: 20px;">🤖</div>
            <div>
                <div style="font-size: 12px; color: #64748b;">Ollama服务</div>
                <div style="font-size: 14px; font-weight: 600; color: {'#10b981' if ollama_status['connected'] else '#ef4444'};">
                    {'✅ 已连接' if ollama_status['connected'] else '❌ 未连接'}
                </div>
            </div>
        </div>
    </div>
    """)

with col2:
    st.html(f"""
    <div style="background-color: #ffffff; padding: 20px; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1);">
        <div style="display: flex; align-items: center; gap: 12px;">
            <div style="width: 40px; height: 40px; background: linear-gradient(135deg, #10b981 0%, #059669 100%); border-radius: 10px; display: flex; align-items: center; justify-content: center; font-size: 20px;">💾</div>
            <div>
                <div style="font-size: 12px; color: #64748b;">ChromaDB</div>
                <div style="font-size: 14px; font-weight: 600; color: #1e293b;">{doc_count} 文本块</div>
            </div>
        </div>
    </div>
    """)

with col3:
    st.html(f"""
    <div style="background-color: #ffffff; padding: 20px; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1);">
        <div style="display: flex; align-items: center; gap: 12px;">
            <div style="width: 40px; height: 40px; background: linear-gradient(135deg, #3b82f6 0%, #2563eb 100%); border-radius: 10px; display: flex; align-items: center; justify-content: center; font-size: 20px;">📚</div>
            <div>
                <div style="font-size: 12px; color: #64748b;">论文数量</div>
                <div style="font-size: 14px; font-weight: 600; color: #1e293b;">{paper_count} 篇</div>
            </div>
        </div>
    </div>
    """)

with col4:
    arxiv_color = "#10b981" if arxiv_connected else "#ef4444"
    arxiv_text = "✅ 可访问" if arxiv_connected else "❌ 不可达"
    st.html(f"""
    <div style="background-color: #ffffff; padding: 20px; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1);">
        <div style="display: flex; align-items: center; gap: 12px;">
            <div style="width: 40px; height: 40px; background: linear-gradient(135deg, #f59e0b 0%, #d97706 100%); border-radius: 10px; display: flex; align-items: center; justify-content: center; font-size: 20px;">🔗</div>
            <div>
                <div style="font-size: 12px; color: #64748b;">arXiv</div>
                <div style="font-size: 14px; font-weight: 600; color: {arxiv_color};">{arxiv_text}</div>
            </div>
        </div>
    </div>
    """)

# ---- 系统健康检查 ----
all_healthy = ollama_status["connected"] and arxiv_connected and doc_count >= 0
healthy_count = sum([ollama_status["connected"], arxiv_connected, True])  # ChromaDB always counts as healthy if running
health_score = int(healthy_count / 3 * 100)
health_color = "#10b981" if health_score == 100 else ("#f59e0b" if health_score >= 66 else "#ef4444")
health_label = "良好" if health_score == 100 else ("部分异常" if health_score >= 66 else "需要关注")

st.html(f"""
<div style="background-color: #ffffff; padding: 24px; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1); margin-top: 20px; margin-bottom: 24px;">
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px;">
        <div style="font-size: 16px; font-weight: 600; color: #1e293b;">🩺 系统健康检查</div>
        <div style="display: flex; align-items: center; gap: 8px;">
            <span style="font-size: 13px; color: #64748b;">综合状态:</span>
            <span style="background-color: {health_color}20; color: {health_color}; padding: 4px 12px; border-radius: 12px; font-size: 13px; font-weight: 600;">{health_label}</span>
        </div>
    </div>
    <div style="display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 12px;">
        <div style="background-color: {'#f0fdf4' if ollama_status['connected'] else '#fef2f2'}; padding: 14px; border-radius: 8px; border-left: 4px solid {'#10b981' if ollama_status['connected'] else '#ef4444'};">
            <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 4px;">
                <span style="font-size: 16px;">🤖</span>
                <span style="font-size: 13px; font-weight: 600; color: #1e293b;">Ollama 服务</span>
                <span style="font-size: 12px; color: {'#10b981' if ollama_status['connected'] else '#ef4444'}; margin-left: auto;">{'✅' if ollama_status['connected'] else '❌'}</span>
            </div>
            <div style="font-size: 12px; color: {'#166534' if ollama_status['connected'] else '#991b1b'};">
                {'{} 已安装 {} 个模型'.format(config.OLLAMA_BASE_URL, len(ollama_service.get_installed_models())) if ollama_status['connected'] else '无法连接到 Ollama 服务'}
            </div>
        </div>
        <div style="background-color: #f0fdf4; padding: 14px; border-radius: 8px; border-left: 4px solid #10b981;">
            <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 4px;">
                <span style="font-size: 16px;">💾</span>
                <span style="font-size: 13px; font-weight: 600; color: #1e293b;">ChromaDB 向量库</span>
                <span style="font-size: 12px; color: #10b981; margin-left: auto;">✅</span>
            </div>
            <div style="font-size: 12px; color: #166534;">{doc_count} 个文本块已索引</div>
        </div>
        <div style="background-color: {'#f0fdf4' if arxiv_connected else '#fef2f2'}; padding: 14px; border-radius: 8px; border-left: 4px solid {'#10b981' if arxiv_connected else '#ef4444'};">
            <div style="display: flex; align-items: center; gap: 8px; margin-bottom: 4px;">
                <span style="font-size: 16px;">🔗</span>
                <span style="font-size: 13px; font-weight: 600; color: #1e293b;">arXiv API</span>
                <span style="font-size: 12px; color: {'#10b981' if arxiv_connected else '#ef4444'}; margin-left: auto;">{'✅' if arxiv_connected else '❌'}</span>
            </div>
            <div style="font-size: 12px; color: {'#166534' if arxiv_connected else '#991b1b'};">
                {'API 可正常访问' if arxiv_connected else 'API 无法访问，请检查网络'}
            </div>
        </div>
    </div>
</div>
""")
st.html("""
<div style="background-color: #ffffff; padding: 24px; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1); margin-top: 20px; margin-bottom: 24px;">
    <div style="font-size: 16px; font-weight: 600; color: #1e293b; margin-bottom: 20px;">🔧 Ollama服务配置</div>
</div>
""")

col_ollama_info, col_models = st.columns(2)

with col_ollama_info:
    st.html(f"""
    <div style="background-color: #f8fafc; padding: 16px; border-radius: 8px; margin-bottom: 16px;">
        <div style="font-size: 13px; font-weight: 500; color: #64748b; margin-bottom: 8px;">🚀 Ollama地址</div>
        <div style="font-size: 14px; color: #1e293b; font-family: monospace;">{config.OLLAMA_BASE_URL}</div>
        <div style="display: flex; align-items: center; gap: 8px; margin-top: 8px;">
            <div style="width: 8px; height: 8px; border-radius: 50%; background-color: {'#10b981' if ollama_status['connected'] else '#ef4444'};"></div>
            <div style="font-size: 12px; color: {'#166534' if ollama_status['connected'] else '#dc2626'};">
                {'连接正常' if ollama_status['connected'] else '连接失败'}
            </div>
        </div>
    </div>
    """)
    
    if st.button("🔗 测试Ollama连接", use_container_width=True):
        status = ollama_service.check_connection()
        if status["connected"]:
            render_info_box("连接成功", "Ollama服务运行正常", "success")
        else:
            render_info_box("连接失败", f"无法连接到Ollama: {status.get('error', '')}", "error")
    
    with st.expander("🔄 重启Ollama服务", expanded=False):
        st.info("💡 **提示**: 如需重启Ollama服务，请在终端中执行以下命令（需要管理员权限）：", icon="ℹ️")
        st.code("systemctl restart ollama", language="bash")
        st.caption("Windows 用户请在服务管理器中重启 'Ollama' 服务，或重启电脑。")
        st.caption("重启后请点击上方「测试Ollama连接」按钮确认服务恢复。")

with col_models:
    installed = ollama_service.get_installed_models()
    if installed:
        models_html_parts = []
        for model_name in installed:
            info = ollama_service.get_model_info(model_name)
            size_str = f"{info['size_gb']}GB" if info.get('size_gb') else "?"
            models_html_parts.append(
                f'<span class="tag tag-primary" title="大小: {size_str}">{model_name} ({size_str})</span>'
            )
        models_html = "".join(models_html_parts)
    else:
        models_html = '<span style="color: #94a3b8;">未检测到本地模型</span>'
    
    st.html(f"""
    <div style="background-color: #f8fafc; padding: 16px; border-radius: 8px;">
        <div style="font-size: 13px; font-weight: 500; color: #64748b; margin-bottom: 8px;">🤖 已安装模型</div>
        <div style="display: flex; flex-wrap: wrap; gap: 6px;">
            {models_html}
        </div>
    </div>
    """)

# ---- 模型下载 ----
with st.expander("📥 下载/拉取模型", expanded=False):
    st.markdown("输入模型名称从 Ollama 拉取模型（如 `qwen2.5:7b`、`nomic-embed-text` 等）")
    col_pull_model, col_pull_btn = st.columns([3, 1])
    with col_pull_model:
        model_to_pull = st.text_input("模型名称", placeholder="例如: qwen2.5:7b", key="model_pull_input", label_visibility="collapsed")
    with col_pull_btn:
        pull_clicked = st.button("📥 拉取模型", use_container_width=True, type="primary")
    
    if pull_clicked and model_to_pull:
        if st.session_state.get("confirm_pull_model"):
            progress_placeholder = st.empty()
            status_placeholder = st.empty()
            try:
                progress_placeholder.info(f"⏳ 正在拉取模型 `{model_to_pull}`，请耐心等待...")
                with st.spinner(f"正在拉取 {model_to_pull}..."):
                    result = ollama_service.pull_model(model_to_pull)
                if result:
                    status_placeholder.success(f"✅ 模型 `{model_to_pull}` 拉取成功！")
                    progress_placeholder.empty()
                    st.rerun()
                else:
                    status_placeholder.error(f"❌ 模型 `{model_to_pull}` 拉取失败，请检查网络和模型名称")
            except Exception as e:
                status_placeholder.error(f"❌ 拉取失败: {str(e)}")
            st.session_state["confirm_pull_model"] = False
        else:
            st.session_state["confirm_pull_model"] = True
            st.warning(f"⚠️ 即将拉取模型 `{model_to_pull}`，下载可能需要几分钟到几十分钟，请确认后再点击", icon="⚠️")

# ---- 模型配置和RAG参数 ----
col_model, col_rag = st.columns(2)

with col_model:
    st.html("""
    <div style="background-color: #ffffff; padding: 24px; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1);">
        <div style="font-size: 16px; font-weight: 600; color: #1e293b; margin-bottom: 20px;">🤖 模型配置</div>
    </div>
    """)
    
    llm_model = st.text_input("生成模型 (LLM)", value=config.OLLAMA_LLM_MODEL, help="用于文本生成的Ollama模型名称")
    embedding_model = st.text_input("嵌入模型 (Embedding)", value=config.OLLAMA_EMBEDDING_MODEL, help="用于文本向量化的Ollama模型名称")
    temperature = st.slider("温度参数", min_value=0.0, max_value=1.0, value=config.OLLAMA_TEMPERATURE, step=0.1, help="控制生成文本的随机性，0=确定性，1=创造性")
    
    col_test_llm, col_test_emb = st.columns(2)
    with col_test_llm:
        if st.button("🧠 测试生成模型", use_container_width=True):
            with st.spinner("测试生成模型..."):
                result = ollama_service.generate("Hello, please respond with 'OK' in Chinese.", model=llm_model)
                if result:
                    render_info_box("测试成功", f"生成模型响应: {result[:100]}", "success")
                else:
                    render_info_box("测试失败", "生成模型无响应，请检查模型是否已安装", "error")
    with col_test_emb:
        if st.button("📊 测试嵌入模型", use_container_width=True):
            with st.spinner("测试嵌入模型..."):
                emb = ollama_service.embed("测试文本", model=embedding_model)
                if emb:
                    render_info_box("测试成功", f"嵌入向量维度: {len(emb)}", "success")
                else:
                    render_info_box("测试失败", "嵌入模型无响应，请检查模型是否已安装", "error")

with col_rag:
    st.html("""
    <div style="background-color: #ffffff; padding: 24px; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1);">
        <div style="font-size: 16px; font-weight: 600; color: #1e293b; margin-bottom: 20px;">🔍 RAG检索参数</div>
    </div>
    """)
    
    top_k = st.number_input("Top-K检索数量", min_value=1, max_value=50, value=config.TOP_K_RETRIEVAL, help="每次检索返回的文本块数量")
    chunk_size = st.number_input("Chunk Size (文本块大小)", min_value=200, max_value=4000, value=config.CHUNK_SIZE, step=100, help="文本切分时每个块的最大字符数")
    chunk_overlap = st.number_input("Chunk Overlap (重叠大小)", min_value=0, max_value=500, value=config.CHUNK_OVERLAP, step=50, help="相邻文本块之间的重叠字符数")

# ---- 保存配置 ----
col_save, col_reset = st.columns(2)
with col_save:
    if st.button("💾 保存配置", type="primary", use_container_width=True):
        db = SessionLocal()
        try:
            old_values = {
                "ollama_llm_model": config.OLLAMA_LLM_MODEL,
                "ollama_embedding_model": config.OLLAMA_EMBEDDING_MODEL,
                "ollama_temperature": config.OLLAMA_TEMPERATURE,
                "top_k_retrieval": config.TOP_K_RETRIEVAL,
                "chunk_size": config.CHUNK_SIZE,
                "chunk_overlap": config.CHUNK_OVERLAP,
            }
            new_values = {
                "ollama_llm_model": llm_model,
                "ollama_embedding_model": embedding_model,
                "ollama_temperature": temperature,
                "top_k_retrieval": top_k,
                "chunk_size": chunk_size,
                "chunk_overlap": chunk_overlap,
            }

            update_system_settings(db, new_values)

            changed = []
            for key in old_values:
                if str(old_values[key]) != str(new_values[key]):
                    changed.append(f"`{key}`: {old_values[key]} → {new_values[key]}")
                    setattr(config, key.upper(), new_values[key])

            if changed:
                st.success("配置已保存并生效")
                with st.expander("查看变更详情", expanded=False):
                    for item in changed:
                        st.write(item)
            else:
                render_info_box("保存成功", "系统配置已保存到数据库（无变更）", "success")
        except Exception as e:
            render_info_box("保存失败", f"无法保存配置: {str(e)}", "error")
        finally:
            db.close()

with col_reset:
    if st.button("🔄 重置所有配置", use_container_width=True):
        if st.session_state.get("confirm_reset_config"):
            try:
                default_values = {
                    "ollama_llm_model": "qwen2.5:7b",
                    "ollama_embedding_model": "nomic-embed-text",
                    "ollama_temperature": 0.7,
                    "top_k_retrieval": 5,
                    "chunk_size": 1000,
                    "chunk_overlap": 150,
                }
                db = SessionLocal()
                try:
                    update_system_settings(db, default_values)
                    # 更新运行时配置
                    config.OLLAMA_LLM_MODEL = "qwen2.5:7b"
                    config.OLLAMA_EMBEDDING_MODEL = "nomic-embed-text"
                    config.OLLAMA_TEMPERATURE = 0.7
                    config.TOP_K_RETRIEVAL = 5
                    config.CHUNK_SIZE = 1000
                    config.CHUNK_OVERLAP = 150
                    render_info_box("重置成功", "所有配置已恢复为默认值", "success")
                    st.rerun()
                finally:
                    db.close()
            except Exception as e:
                render_info_box("重置失败", f"无法重置配置: {str(e)}", "error")
            st.session_state["confirm_reset_config"] = False
        else:
            st.session_state["confirm_reset_config"] = True
            st.warning("⚠️ 此操作将把所有配置恢复为默认值，请再次点击确认", icon="⚠️")

# ---- arXiv配置和数据存储路径 ----
col_arxiv, col_storage = st.columns(2)

with col_arxiv:
    arxiv_status_color = "#10b981" if arxiv_connected else "#ef4444"
    arxiv_status_text = "连接正常" if arxiv_connected else "无法连接"
    st.html(f"""
    <div style="background-color: #ffffff; padding: 24px; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1); margin-top: 20px;">
        <div style="font-size: 16px; font-weight: 600; color: #1e293b; margin-bottom: 20px;">🔗 arXiv服务配置</div>
        <div style="display: grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 16px;">
            <div style="background-color: #f8fafc; padding: 12px; border-radius: 8px;">
                <div style="font-size: 12px; color: #64748b;">最大返回数量</div>
                <div style="font-size: 14px; font-weight: 600; color: #1e293b;">{config.ARXIV_MAX_RESULTS}</div>
            </div>
            <div style="background-color: #f8fafc; padding: 12px; border-radius: 8px;">
                <div style="font-size: 12px; color: #64748b;">超时时间</div>
                <div style="font-size: 14px; font-weight: 600; color: #1e293b;">{config.ARXIV_TIMEOUT}秒</div>
            </div>
        </div>
        <div style="display: flex; align-items: center; gap: 8px; padding: 8px 12px; background-color: {'#f0fdf4' if arxiv_connected else '#fef2f2'}; border-radius: 8px; margin-bottom: 16px;">
            <div style="width: 8px; height: 8px; border-radius: 50%; background-color: {arxiv_status_color};"></div>
            <div style="font-size: 12px; color: {'#166534' if arxiv_connected else '#dc2626'};">
                {arxiv_status_text}
            </div>
        </div>
    </div>
    """)
    
    if st.button("🌐 测试arXiv连接", use_container_width=True):
        with st.spinner("测试arXiv连接..."):
            if arxiv_service.check_connection():
                render_info_box("连接成功", "arXiv API可正常访问", "success")
            else:
                render_info_box("连接失败", "无法访问arXiv API，请检查网络连接", "error")

with col_storage:
    # ---- 磁盘使用信息 ----
    db_size_str = "未知"
    upload_size_str = "未知"
    chroma_size_str = "未知"
    db_size_bytes = 0
    upload_size_bytes = 0
    chroma_size_bytes = 0

    # 计算数据库文件大小
    db_path = config.SQLITE_DATABASE_PATH
    if os.path.exists(db_path):
        db_size_bytes = os.path.getsize(db_path)
        db_size_str = f"{db_size_bytes / (1024 * 1024):.2f} MB" if db_size_bytes > 1024 * 1024 else f"{db_size_bytes / 1024:.2f} KB"

    # 计算上传目录大小
    upload_dir = config.UPLOAD_DIRECTORY
    if os.path.exists(upload_dir):
        try:
            upload_size_bytes = sum(
                os.path.getsize(os.path.join(dirpath, filename))
                for dirpath, dirnames, filenames in os.walk(upload_dir)
                for filename in filenames
            )
            upload_size_str = f"{upload_size_bytes / (1024 * 1024):.2f} MB" if upload_size_bytes > 1024 * 1024 else f"{upload_size_bytes / 1024:.2f} KB"
        except Exception:
            upload_size_str = "计算失败"

    # 计算ChromaDB存储大小
    chroma_dir = config.CHROMA_PERSIST_DIRECTORY
    if os.path.exists(chroma_dir):
        try:
            chroma_size_bytes = sum(
                os.path.getsize(os.path.join(dirpath, filename))
                for dirpath, dirnames, filenames in os.walk(chroma_dir)
                for filename in filenames
            )
            chroma_size_str = f"{chroma_size_bytes / (1024 * 1024):.2f} MB" if chroma_size_bytes > 1024 * 1024 else f"{chroma_size_bytes / 1024:.2f} KB"
        except Exception:
            chroma_size_str = "计算失败"

    total_size_bytes = db_size_bytes + upload_size_bytes + chroma_size_bytes
    total_size_str = f"{total_size_bytes / (1024 * 1024):.2f} MB" if total_size_bytes > 1024 * 1024 else f"{total_size_bytes / 1024:.2f} KB"

    st.html(f"""
    <div style="background-color: #ffffff; padding: 24px; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1); margin-top: 20px;">
        <div style="font-size: 16px; font-weight: 600; color: #1e293b; margin-bottom: 20px;">💾 数据存储路径 & 磁盘使用</div>
        <div style="display: flex; flex-direction: column; gap: 12px;">
            <div style="background-color: #f8fafc; padding: 12px; border-radius: 8px;">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <div>
                        <div style="font-size: 11px; color: #64748b;">SQLite数据库</div>
                        <div style="font-size: 12px; color: #1e293b; font-family: monospace;">{config.SQLITE_DATABASE_PATH}</div>
                    </div>
                    <span style="font-size: 12px; font-weight: 600; color: #6366f1;">{db_size_str}</span>
                </div>
            </div>
            <div style="background-color: #f8fafc; padding: 12px; border-radius: 8px;">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <div>
                        <div style="font-size: 11px; color: #64748b;">PDF上传目录</div>
                        <div style="font-size: 12px; color: #1e293b; font-family: monospace;">{config.UPLOAD_DIRECTORY}</div>
                    </div>
                    <span style="font-size: 12px; font-weight: 600; color: #3b82f6;">{upload_size_str}</span>
                </div>
            </div>
            <div style="background-color: #f8fafc; padding: 12px; border-radius: 8px;">
                <div style="display: flex; justify-content: space-between; align-items: center;">
                    <div>
                        <div style="font-size: 11px; color: #64748b;">ChromaDB存储</div>
                        <div style="font-size: 12px; color: #1e293b; font-family: monospace;">{config.CHROMA_PERSIST_DIRECTORY}</div>
                    </div>
                    <span style="font-size: 12px; font-weight: 600; color: #10b981;">{chroma_size_str}</span>
                </div>
            </div>
            <div style="background-color: #e0e7ff; padding: 10px 12px; border-radius: 8px; display: flex; justify-content: space-between; align-items: center;">
                <span style="font-size: 12px; font-weight: 600; color: #4f46e5;">📦 总计</span>
                <span style="font-size: 14px; font-weight: 700; color: #4f46e5;">{total_size_str}</span>
            </div>
        </div>
    </div>
    """)

# ---- 高级操作 ----
st.html("""
<div style="background-color: #fef2f2; border: 2px solid #fca5a5; padding: 24px; border-radius: 12px; margin-top: 24px;">
    <div style="display: flex; align-items: center; gap: 10px; margin-bottom: 16px;">
        <span style="font-size: 24px;">⚠️</span>
        <div>
            <div style="font-size: 16px; font-weight: 700; color: #991b1b;">危险操作区域</div>
            <div style="font-size: 13px; color: #dc2626; margin-top: 2px;">以下操作可能影响系统数据完整性，请在确认了解后果后再执行</div>
        </div>
    </div>
    <div style="background-color: #fff1f2; border: 1px solid #fecdd3; padding: 12px 16px; border-radius: 8px; margin-bottom: 20px;">
        <div style="font-size: 13px; color: #9f1239; line-height: 1.6;">
            <strong>🔴 重要提醒：</strong>初始化数据库和清理无效索引为不可逆操作，建议在操作前先使用下方「备份数据库」功能创建备份。
        </div>
    </div>
</div>
""")

# ---- 危险操作 ----
st.markdown("##### 🔴 危险操作")
st.caption("以下操作不可逆，请谨慎操作")
col_danger1, col_danger2 = st.columns(2)

with col_danger1:
    if st.button("🔄 初始化数据库", use_container_width=True):
        if st.session_state.get("confirm_init_db"):
            db = SessionLocal()
            try:
                initialize_database(db)
                render_info_box("操作完成", "数据库初始化完成", "success")
            except Exception as e:
                render_info_box("操作失败", f"初始化失败: {str(e)}", "error")
            finally:
                db.close()
            st.session_state["confirm_init_db"] = False
        else:
            st.session_state["confirm_init_db"] = True
            st.warning("⚠️ 再次点击确认初始化数据库", icon="⚠️")
            st.caption("此操作将清除所有数据库表并重新创建，已有数据将丢失。")

with col_danger2:
    if st.button("🗑️ 清理无效索引", use_container_width=True):
        if st.session_state.get("confirm_cleanup"):
            try:
                vector_store.cleanup_invalid_indices()
                render_info_box("操作完成", "无效索引已清理", "success")
            except Exception as e:
                render_info_box("操作失败", f"清理失败: {str(e)}", "error")
            st.session_state["confirm_cleanup"] = False
        else:
            st.session_state["confirm_cleanup"] = True
            st.warning("⚠️ 再次点击确认清理无效索引", icon="⚠️")
            st.caption("将移除ChromaDB中已不存在的论文对应的向量索引。")

# ---- 维护操作 ----
st.markdown("---")
st.markdown("##### 🟢 维护操作")
st.caption("以下操作不会损害数据，可安全执行")
col_maint1, col_maint2, col_maint3 = st.columns(3)

with col_maint1:
    if st.button("📊 知识库状态", use_container_width=True):
        doc_count2 = vector_store.get_document_count()
        db2 = SessionLocal()
        paper_count2 = get_paper_count(db2)
        db2.close()
        st.info(f"知识库文本块: {doc_count2} | 论文总数: {paper_count2}")

with col_maint2:
    if st.button("📋 系统状态", use_container_width=True):
        ollama_ok = ollama_service.check_connection()["connected"]
        models = ollama_service.get_installed_models()
        st.info(f"Ollama: {'✅' if ollama_ok else '❌'} | 模型: {len(models)}个 | 知识库: {vector_store.get_document_count()}块")

with col_maint3:
    if st.button("💾 备份数据库", use_container_width=True):
        db_path = config.SQLITE_DATABASE_PATH
        if os.path.exists(db_path):
            try:
                backup_dir = os.path.join(os.path.dirname(db_path), "backups")
                os.makedirs(backup_dir, exist_ok=True)
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                backup_name = f"research_backup_{timestamp}.db"
                backup_path = os.path.join(backup_dir, backup_name)
                shutil.copy2(db_path, backup_path)
                file_size = os.path.getsize(backup_path)
                size_mb = file_size / (1024 * 1024)
                render_info_box(
                    "备份成功",
                    f"数据库已备份到: {backup_path}\n文件大小: {size_mb:.2f} MB",
                    "success"
                )
            except Exception as e:
                render_info_box("备份失败", f"无法备份数据库: {str(e)}", "error")
        else:
            render_info_box("备份失败", f"数据库文件不存在: {db_path}", "error")

# ---- 系统信息 ----
st.html("""
<div style="background-color: #ffffff; padding: 24px; border-radius: 12px; box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1); margin-top: 24px;">
    <div style="font-size: 16px; font-weight: 600; color: #1e293b; margin-bottom: 20px;">💻 系统信息</div>
</div>
""")

try:
    import streamlit as st_version_module
    st_version = st_version_module.__version__
except Exception:
    st_version = "未知"

python_version = sys.version.split()[0]
os_info = f"{platform.system()} {platform.release()}"
processor = platform.processor() or "未知"

col_sys1, col_sys2, col_sys3, col_sys4 = st.columns(4)
with col_sys1:
    st.html(f"""
    <div style="background-color: #f8fafc; padding: 16px; border-radius: 8px; text-align: center;">
        <div style="font-size: 12px; color: #64748b; margin-bottom: 4px;">Python</div>
        <div style="font-size: 16px; font-weight: 600; color: #1e293b;">{python_version}</div>
    </div>
    """)
with col_sys2:
    st.html(f"""
    <div style="background-color: #f8fafc; padding: 16px; border-radius: 8px; text-align: center;">
        <div style="font-size: 12px; color: #64748b; margin-bottom: 4px;">Streamlit</div>
        <div style="font-size: 16px; font-weight: 600; color: #1e293b;">{st_version}</div>
    </div>
    """)
with col_sys3:
    st.html(f"""
    <div style="background-color: #f8fafc; padding: 16px; border-radius: 8px; text-align: center;">
        <div style="font-size: 12px; color: #64748b; margin-bottom: 4px;">操作系统</div>
        <div style="font-size: 16px; font-weight: 600; color: #1e293b;">{os_info}</div>
    </div>
    """)
with col_sys4:
    st.html(f"""
    <div style="background-color: #f8fafc; padding: 16px; border-radius: 8px; text-align: center;">
        <div style="font-size: 12px; color: #64748b; margin-bottom: 4px;">处理器</div>
        <div style="font-size: 14px; font-weight: 600; color: #1e293b;">{processor}</div>
    </div>
    """)