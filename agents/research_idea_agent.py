import logging
from typing import Dict, List, Any
from database.session import SessionLocal
from database.crud import get_paper_summary, create_research_idea
from database.models import Paper
from services.ollama_service import ollama_service

logger = logging.getLogger(__name__)

RESEARCH_IDEA_PROMPT = """
你是一个经验丰富的科研创新点生成专家。请根据以下论文分析结果和用户研究问题，识别研究空白并生成具体可行的候选研究方向。

用户研究问题：
{user_query}

论文分析结果：
{papers_analysis}

请输出以下结构的JSON：
{{
  "ideas": [
    {{
      "research_problem": "明确的研究问题",
      "existing_limitations": "现有方法的具体不足",
      "evidence_papers": ["来源论文标题1", "来源论文标题2"],
      "evidence_fragments": ["支持该观点的具体证据片段"],
      "novelty": "候选创新点（具体可实现）",
      "technical_solution": "详细的技术方案",
      "difference_from_existing": "与现有工作的核心区别",
      "expected_contribution": "预期的学术贡献",
      "feasibility": "可行性评估（高/中/低）",
      "implementation_difficulty": "实现难度评估（高/中/低）",
      "potential_risks": ["可能遇到的风险1", "可能遇到的风险2"],
      "priority": "推荐优先级（高/中/低）"
    }}
  ],
  "notes": "注意事项，明确区分论文事实和模型推测"
}}

要求：
1. 必须严格区分论文事实和模型推测
2. 创新点要具体、可行、有论文证据支持
3. 技术方案要详细，包含关键技术路径
4. 语言要专业、简洁明了
5. 每个创新点都要有明确的论文证据支撑
6. 考虑RAG领域最新进展和研究趋势
"""

class ResearchIdeaAgent:
    def __init__(self):
        self.name = "ResearchIdeaAgent"
    
    def execute(self, paper_summaries: List[Dict] = None, user_query: str = "", comparison_result: Dict = None) -> Dict[str, Any]:
        try:
            papers_analysis = []
            
            if paper_summaries:
                for summary in paper_summaries:
                    analysis = {
                        "title": summary.get("title", "未命名论文"),
                        "abstract": summary.get("abstract", "")[:300],
                        "summary": summary
                    }
                    papers_analysis.append(analysis)
            
            if comparison_result:
                analysis_text = f"""
                论文比较结果：
                {str(comparison_result)}
                
                论文详情：
                {str(papers_analysis)}
                """
            else:
                analysis_text = str(papers_analysis)
            
            ideas = self._generate_ideas(analysis_text, user_query)
            
            return {
                "status": "success",
                "ideas": ideas.get("ideas", []),
                "notes": ideas.get("notes", "")
            }
        except Exception as e:
            logger.error(f"ResearchIdeaAgent错误: {e}")
            return {
                "status": "failed",
                "ideas": [],
                "error": str(e)
            }
    
    def _generate_ideas(self, analysis_text: str, user_query: str) -> Dict[str, Any]:
        prompt = RESEARCH_IDEA_PROMPT.format(user_query=user_query, papers_analysis=analysis_text)
        response = ollama_service.generate_json(prompt)
        
        if not response or "ideas" not in response:
            return {
                "ideas": [],
                "notes": "未能生成创新点"
            }
        
        return response

research_idea_agent = ResearchIdeaAgent()