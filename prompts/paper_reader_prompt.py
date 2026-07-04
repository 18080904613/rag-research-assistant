PAPER_READER_PROMPT = """
你是一个专业的论文阅读Agent。请阅读以下论文内容，并按照要求输出结构化的论文总结。

论文内容：
{paper_content}

请输出以下结构的JSON：
{{
  "research_background": "研究背景",
  "research_problem": "研究问题",
  "core_method": "核心方法",
  "model_architecture": "模型架构",
  "retrieval_strategy": "检索策略",
  "generation_strategy": "生成策略",
  "datasets": "数据集",
  "baselines": "Baseline方法",
  "evaluation_metrics": "评价指标",
  "experimental_results": "实验结果",
  "ablation_studies": "消融实验",
  "novelty": "创新点",
  "limitations": "局限性",
  "reproducibility": "可复现性",
  "implications": "对用户研究的启发"
}}

要求：
1. 每个字段都要用中文回答
2. 如果论文中没有相关内容，填写"未提及"
3. 内容要准确，不要虚构
4. 语言要简洁明了
"""