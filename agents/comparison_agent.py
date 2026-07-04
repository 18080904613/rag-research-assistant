import logging
from typing import Dict, List, Any
from database.session import SessionLocal
from database.crud import get_paper_summary
from database.models import Paper
from services.ollama_service import ollama_service

logger = logging.getLogger(__name__)

COMPARISON_PROMPT = """
你是一个专业的论文对比分析专家。请深入比较以下多篇论文，从多个维度进行系统性分析，并输出对比分析结果。

论文信息：
{papers_info}

请输出以下结构的JSON：
{{
  "comparison_table": [
    {{
      "dimension": "比较维度",
      "paper_1": "论文1的内容",
      "paper_2": "论文2的内容"
    }}
  ],
  "similarities": ["共同点1", "共同点2", ...],
  "differences": ["差异点1", "差异点2", ...],
  "strengths": {{
    "paper_1": ["优势1", "优势2"],
    "paper_2": ["优势1", "优势2"]
  }},
  "limitations": {{
    "paper_1": ["局限1", "局限2"],
    "paper_2": ["局限1", "局限2"]
  }},
  "applicable_scenarios": ["场景1", "场景2", ...],
  "trends": ["趋势1", "趋势2", ...],
  "unsolved_problems": ["问题1", "问题2", ...]
}}

比较维度包括：
- 研究问题：论文试图解决的核心问题
- 核心方法：采用的主要技术方法和创新点
- RAG类型：单跳/多跳/图RAG/自适应RAG等
- 检索策略和粒度：检索方法、文本块大小、索引方式
- 重排序和查询改写：是否使用重排序、查询改写策略
- 生成模型：使用的语言模型、参数规模
- 是否需要训练：是否需要额外训练数据和训练过程
- 是否调用额外LLM：是否使用多个LLM协作
- 数据集：使用的数据集名称、规模、领域
- Baseline：对比的基线方法
- 评价指标：使用的评价指标（如EM、F1、BLEU、ROUGE等）
- 实验结果：主要实验结果和关键数值
- 计算开销：推理延迟、显存占用、计算资源需求
- 优点和局限：各方法的优缺点

要求：
1. 每个字段都要用中文详细回答，内容要具体
2. 如果论文中没有相关内容，填写"论文中未明确说明"
3. 内容要准确，严格基于论文信息，不要虚构
4. 比较分析要深入，不仅列出表面差异，还要分析背后的原因
5. 对于RAG相关论文，重点关注检索-生成协同优化策略
6. 实验结果部分尽量提取具体数值进行比较
7. 发展趋势部分要结合多篇论文总结领域发展方向
8. 未解决问题部分要指出当前研究的空白和挑战
"""

class ComparisonAgent:
    def __init__(self):
        self.name = "ComparisonAgent"
    
    def execute(self, paper_summaries: List[Dict]) -> Dict[str, Any]:
        try:
            if len(paper_summaries) < 2:
                return {"status": "failed", "error": "至少需要两篇论文总结进行比较"}
            
            papers_info = []
            
            for i, summary in enumerate(paper_summaries):
                paper_data = {
                    "paper_number": i + 1,
                    "title": summary.get("title", f"论文{i+1}"),
                    "authors": summary.get("authors", ""),
                    "abstract": summary.get("abstract", "")[:300],
                    "summary": summary
                }
                papers_info.append(paper_data)
            
            comparison_result = self._generate_comparison(papers_info)
            
            return {
                "status": "success",
                "comparison": comparison_result,
                "paper_count": len(papers_info)
            }
        except Exception as e:
            logger.error(f"ComparisonAgent错误: {e}")
            return {
                "status": "failed",
                "comparison": {},
                "error": str(e)
            }
    
    def _generate_comparison(self, papers_info: List[Dict]) -> Dict[str, Any]:
        papers_text = str(papers_info)
        prompt = COMPARISON_PROMPT.format(papers_info=papers_text)
        
        response = ollama_service.generate_json(prompt)
        
        if not response or "comparison_table" not in response:
            return self._generate_default_comparison(papers_info)
        
        return response
    
    def _generate_default_comparison(self, papers_info: List[Dict]) -> Dict[str, Any]:
        dimensions = [
            "研究问题", "核心方法", "RAG类型", "检索策略和粒度",
            "重排序和查询改写", "生成模型", "是否需要训练", "是否调用额外LLM",
            "数据集", "Baseline", "评价指标", "实验结果", "计算开销", "优点和局限"
        ]
        
        table = []
        for dimension in dimensions:
            row = {"dimension": dimension}
            for i, paper in enumerate(papers_info):
                row[f"paper_{i+1}"] = "论文中未明确说明"
            table.append(row)
        
        return {
            "comparison_table": table,
            "similarities": [],
            "differences": [],
            "strengths": {},
            "limitations": {},
            "applicable_scenarios": [],
            "trends": [],
            "unsolved_problems": []
        }

comparison_agent = ComparisonAgent()