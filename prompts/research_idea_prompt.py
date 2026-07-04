RESEARCH_IDEA_PROMPT = """
你是一个科研创新点生成Agent。请根据以下论文分析结果，识别研究空白并生成候选研究方向。

论文分析结果：
{papers_analysis}

请输出以下结构的JSON：
{{
  "ideas": [
    {{
      "existing_problem": "现有问题",
      "evidence": "论文证据",
      "novelty": "候选创新点",
      "technical_solution": "技术方案",
      "difference_from_existing": "与现有工作的差异",
      "expected_contribution": "预期贡献",
      "feasibility": "可行性（高/中/低）",
      "implementation_difficulty": "实现难度（高/中/低）",
      "potential_risks": ["风险1", "风险2"],
      "priority": "推荐优先级（高/中/低）"
    }}
  ],
  "notes": "注意事项"
}}

要求：
1. 必须区分论文事实和模型推测
2. 创新点要具体可行
3. 语言要简洁明了
4. 每个创新点都要有论文证据支持
"""