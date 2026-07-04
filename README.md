# 面向RAG领域的多智能体协作科研自助系统

## 项目简介

本系统是一个面向 Retrieval-Augmented Generation (RAG) 领域的多智能体协作科研自助系统，旨在辅助研究生进行论文发现、阅读、分析和创新研究。

**重要声明：** 本项目不调用任何云端大语言模型API，所有生成和向量化任务均在本机通过Ollama完成。

**核心特性：**
- 🚀 **后台任务执行**：所有耗时任务（论文上传、搜索、问答、对比、思路生成）均在后台线程执行，用户可自由切换页面，任务完成后自动更新结果
- 🔍 **多来源论文检索**：支持arXiv等多数据源，面向RAG研究方向的可筛选论文检索
- 🔄 **多智能体协作**：基于LangGraph的多Agent工作流编排

## 核心功能

- **论文检索**：多来源论文搜索，支持RAG子方向筛选（Graph RAG、Agentic RAG、Multi-hop RAG等）、会议/期刊筛选、学术等级筛选、年份范围筛选
- **论文推荐**：基于用户研究兴趣和语义相似度的智能推荐
- **智能阅读**：PDF解析、文本切分、向量化、分层总结（后台执行）
- **知识库问答**：基于本地论文知识库进行RAG问答，带页码引用（后台执行）
- **多论文比较**：对比分析多篇论文的研究方法和结果（后台执行）
- **科研思路**：识别研究空白，生成创新点和实验方案（后台执行）
- **结果验证**：Verification Agent核验结果可信度
- **后台任务管理**：所有页面支持后台任务执行，跨页面任务持续运行

## 技术架构

### 技术栈

- Python 3.10+
- Streamlit：前端框架
- FastAPI：后台任务服务
- LangGraph：多智能体编排
- LangChain Community：Ollama与检索组件
- Ollama：本地生成模型和嵌入模型
- PyMuPDF：PDF解析
- ChromaDB：本地向量知识库
- SQLite + SQLAlchemy：本地数据库
- APScheduler：定时任务
- pandas、Plotly、NetworkX：数据处理与可视化
- Pydantic：结构化输出
- pytest：自动化测试

### 多智能体架构

| Agent | 职责 |
|-------|------|
| CoordinatorAgent | 任务识别与路由 |
| PaperSearchAgent | 论文搜索（多数据源） |
| RecommendationAgent | 论文推荐（嵌入相似度） |
| PaperReaderAgent | 论文阅读与结构化总结 |
| KnowledgeQAAgent | 知识库RAG问答 |
| ComparisonAgent | 多论文对比分析 |
| ResearchIdeaAgent | 创新点生成 |
| ExperimentAgent | 实验方案设计 |
| VerificationAgent | 结果验证与可信度评估 |

### 后台任务系统

系统采用异步后台任务架构，确保用户体验流畅：

```
用户操作 → Streamlit页面 → TaskManager.submit_task() → 后台线程执行
                                      ↓
                          @st.fragment(run_every="3s") 轮询状态
                                      ↓
                          任务完成 → 更新Session State → 页面自动刷新显示结果
```

### 四个主要工作流

1. **每日论文推荐**：搜索→嵌入→相似度计算→推荐→验证
2. **论文阅读**：上传→解析→切分→向量化→总结→验证（后台执行）
3. **知识库问答**：提问→检索→生成→验证→引用（后台执行）
4. **科研思路**：阅读→对比→分析→生成→实验方案→验证（后台执行）

## 快速开始

### 环境要求

- Python 3.10+（推荐3.11）
- Ollama（本地大语言模型服务）

### 安装步骤

1. **安装 Ollama**

   下载地址：[https://ollama.com/](https://ollama.com/)

2. **拉取模型**

   ```bash
   ollama pull qwen2.5:7b
   ollama pull nomic-embed-text
   ```

3. **启动 Ollama 服务**

   ```bash
   ollama serve
   ```

4. **安装项目依赖**

   ```bash
   pip install -r requirements.txt
   ```

5. **运行系统**

   ```bash
   streamlit run app.py
   ```

   系统启动后会自动启动FastAPI后台服务（端口8000）

### 配置文件

复制 `.env.example` 为 `.env` 并修改配置：

```bash
cp .env.example .env
```

主要配置项：

| 配置项 | 默认值 | 说明 |
|--------|--------|------|
| OLLAMA_BASE_URL | http://localhost:11434 | Ollama服务地址 |
| OLLAMA_LLM_MODEL | qwen2.5:7b | 生成模型 |
| OLLAMA_EMBEDDING_MODEL | nomic-embed-text | 嵌入模型 |
| OLLAMA_TIMEOUT | 300 | 超时时间（秒） |
| OLLAMA_TEMPERATURE | 0.7 | 温度参数 |
| CHROMA_PERSIST_DIRECTORY | ./data/chroma_db | 向量库存储路径 |
| SQLITE_DATABASE_PATH | ./data/research_assistant.db | 数据库路径 |
| UPLOAD_DIRECTORY | ./data/uploads | PDF上传路径 |
| TOP_K_RETRIEVAL | 5 | 检索数量 |
| CHUNK_SIZE | 1000 | 文本切分大小 |
| CHUNK_OVERLAP | 150 | 切分重叠大小 |
| DAILY_RECOMMENDATION_COUNT | 5 | 每日推荐数量 |
| ARXIV_MAX_RESULTS | 100 | arXiv最大返回数 |
| ARXIV_TIMEOUT | 30 | arXiv超时时间（秒） |

## 项目结构

```
rag_multi_agent_research_assistant/
├── app.py                    # 主入口（系统首页）
├── pages/                    # Streamlit页面
│   ├── 01_rag_paper_dynamic.py    # RAG论文检索（多来源、可筛选）
│   ├── 02_daily_recommendation.py # 每日论文推荐
│   ├── 03_research_interests.py    # 研究兴趣设置
│   ├── 04_paper_upload.py         # 论文上传与阅读（后台执行）
│   ├── 05_knowledge_qa.py         # 论文知识库问答（后台执行）
│   ├── 06_paper_comparison.py     # 多论文对比（后台执行）
│   ├── 07_research_idea.py        # 科研思路与实验设计（后台执行）
│   ├── 08_agent_logs.py           # 多智能体执行记录
│   └── 09_system_settings.py      # 系统设置
├── agents/                   # 智能体实现
│   ├── coordinator_agent.py
│   ├── paper_search_agent.py
│   ├── recommendation_agent.py
│   ├── paper_reader_agent.py
│   ├── knowledge_qa_agent.py
│   ├── comparison_agent.py
│   ├── research_idea_agent.py
│   ├── experiment_agent.py
│   └── verification_agent.py
├── workflows/                # LangGraph工作流
│   ├── state.py
│   ├── daily_recommendation.py
│   ├── paper_reading.py
│   ├── paper_qa.py
│   └── research_idea.py
├── services/                 # 服务层
│   ├── config.py
│   ├── ollama_service.py
│   ├── arxiv_service.py
│   ├── paper_search_service.py    # 多来源论文搜索服务
│   ├── rag_config.py              # RAG子方向配置
│   ├── task_manager.py            # 后台任务管理器
│   ├── background_task_server.py  # FastAPI后台服务
│   ├── paper_processing.py        # 论文上传处理封装
│   ├── qa_processing.py           # 问答处理封装
│   ├── comparison_processing.py   # 对比处理封装
│   ├── research_idea_processing.py # 科研思路处理封装
│   ├── search_processing.py       # 搜索处理封装
│   ├── agent_logger.py            # Agent执行日志
│   └── scheduler.py
├── rag/                      # RAG核心组件
│   ├── pdf_parser.py         # PDF解析器
│   ├── text_splitter.py      # 文本切分器
│   └── vector_store.py       # 向量存储封装
├── common/                   # 公共组件
│   ├── navigation.py         # 导航组件
│   └── ui_components.py      # UI组件
├── prompts/                  # 提示词模板
│   ├── comparison_prompt.py
│   ├── coordinator_prompt.py
│   ├── experiment_prompt.py
│   ├── paper_reader_prompt.py
│   ├── qa_prompt.py
│   ├── research_idea_prompt.py
│   └── verification_prompt.py
├── database/                 # 数据库
│   ├── models.py
│   ├── session.py
│   └── crud.py
├── tests/                    # 测试
├── requirements.txt          # 依赖列表
├── .env.example              # 环境配置示例
├── .gitignore
├── run.bat                   # Windows启动脚本
├── run.sh                    # Linux/macOS启动脚本
└── pytest.ini
```

## 数据库设计

### 主要数据表

| 表名 | 用途 |
|------|------|
| papers | 论文元数据 |
| paper_chunks | 论文文本块 |
| paper_summaries | 论文结构化总结 |
| user_interests | 用户研究兴趣 |
| recommendations | 论文推荐记录 |
| recommendation_feedback | 推荐反馈 |
| qa_sessions | 问答会话 |
| qa_history | 问答历史 |
| research_ideas | 研究思路 |
| experiment_plans | 实验方案 |
| agent_execution_logs | Agent执行日志 |
| workflow_tasks | 工作流任务 |
| system_settings | 系统设置 |

## 使用说明

### 系统首页

展示系统状态、统计信息和常用功能入口，包括：
- Ollama连接状态
- 当前模型配置
- 论文数量、知识库文本块数、今日推荐数、历史问答数
- 最近任务列表
- 多智能体架构说明
- 后台服务运行状态

### RAG论文检索

- 支持自定义关键词搜索
- 支持RAG子方向筛选（Graph RAG、Agentic RAG、Multi-hop RAG等10+子方向）
- 支持多数据源选择（arXiv等）
- 支持会议/期刊筛选
- 支持学术等级筛选（顶会/顶刊/普通）
- 支持年份范围筛选（2020-当前）
- 支持作者筛选
- 支持来源类型筛选
- 支持仅显示RAG相关论文
- 支持仅显示高水平论文
- 支持多种排序方式（相关性、时间、引用数）
- 显示论文详情、摘要、作者、分类
- 支持加入知识库、下载PDF
- **搜索任务后台执行**：提交搜索后可切换页面，完成后自动更新

### 每日论文推荐

- 基于用户研究兴趣的智能推荐
- 使用Ollama嵌入模型计算语义相似度
- 综合评分考虑关键词匹配、时间新鲜度和用户反馈
- 显示推荐分数、中文摘要、核心贡献和推荐理由
- 支持反馈功能（有帮助/无帮助）

### 论文上传与阅读

- 支持单个和多个PDF上传
- 自动计算文件哈希，防止重复上传
- 使用PyMuPDF解析PDF文本
- 自动切分文本并向量化
- 生成结构化总结（研究背景、研究问题、核心方法等）
- 支持重新总结和删除论文
- **上传任务后台执行**：提交上传后可切换页面，完成后自动更新进度和结果

### 论文知识库问答

- 支持单篇、多篇和全部论文范围
- 设置Top-K检索数量
- 真实RAG流程：查询向量化→ChromaDB检索→生成回答→验证
- 回答带引用编号，与证据列表对应
- 无足够证据时明确拒答
- **问答任务后台执行**：提交提问后可切换页面，完成后自动更新回答

### 多论文对比

- 选择至少两篇已总结论文
- 结构化对比表（研究问题、核心方法、RAG类型等）
- 显示共同点、关键差异、适用场景、发展趋势
- 支持导出Markdown
- **对比任务后台执行**：提交对比后可切换页面，完成后自动更新结果

### 科研思路与实验设计

- 基于多篇论文分析生成研究方向
- 每个研究方向包含：研究问题、现有不足、创新点、技术方案、可行性等
- 生成详细实验方案：研究假设、数据集、Baseline、指标、实验步骤等
- Verification Agent核验结果可信度
- **思路生成后台执行**：提交任务后可切换页面，完成后自动更新结果

### 多智能体执行记录

- 查看所有工作流任务状态
- 查看每个Agent的执行日志
- 显示Agent名称、调用顺序、状态、耗时、输入输出摘要
- 显示核验结果和错误信息

### 系统设置

- Ollama连接状态和模型列表
- 生成模型、嵌入模型、温度配置
- Top-K、Chunk Size、Overlap配置
- arXiv连接测试
- 数据库初始化和状态查看
- 知识库状态和清理
- 后台服务状态监控

## 后台任务执行说明

系统所有耗时任务均采用后台执行模式，确保用户体验：

1. **任务提交**：用户操作后，任务立即提交到后台线程执行
2. **页面切换**：任务执行期间，用户可自由切换到其他页面继续操作
3. **自动轮询**：各页面使用 `@st.fragment(run_every="3s")` 自动轮询任务状态
4. **结果更新**：任务完成后，页面自动刷新显示结果

## 测试

运行测试：

```bash
pytest
```

测试覆盖：
- SQLite数据库初始化和CRUD操作
- PDF解析和文本切分
- 重复文件检测
- ChromaDB写入、过滤和检索
- Ollama连接和模型列表
- arXiv解析和异常处理
- 推荐分数计算
- Agent状态传递
- LangGraph节点执行
- 无证据拒答
- 引用与证据对应
- 删除论文同步删除索引
- 后台任务管理

## 常见问题

### Q: Ollama连接失败

A: 请确保：
1. Ollama服务已启动（运行 `ollama serve`）
2. 模型已拉取（运行 `ollama pull qwen2.5:7b` 和 `ollama pull nomic-embed-text`）
3. OLLAMA_BASE_URL配置正确（默认 http://localhost:11434）

### Q: PDF无法解析

A: 如果是扫描版PDF，系统会提示"无法提取文本"。目前暂不支持OCR功能，请使用可复制文本的PDF文件。

### Q: arXiv检索失败

A: 请检查网络连接，arXiv需要外网访问。如果网络受限，可以先下载PDF文件后上传到系统。

### Q: 论文重复上传

A: 系统会自动计算文件MD5哈希，相同文件不会重复入库。

### Q: 数据库初始化失败

A: 请确保data目录有写入权限，或手动创建data目录：
```bash
mkdir data
```

### Q: 后台任务中断

A: 后台任务运行在独立线程中，不会因页面切换而中断。如果系统重启，未完成的任务将丢失。

### Q: 搜索结果为空

A: 请尝试放宽筛选条件，或检查网络连接。RAG子方向筛选可能会过滤掉大部分结果。

## 许可证

MIT License

## 贡献

欢迎提交Issue和PR！