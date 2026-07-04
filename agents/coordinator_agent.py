import json
import logging
from typing import Dict, Any
from services.ollama_service import ollama_service

logger = logging.getLogger(__name__)

COORDINATOR_PROMPT = """
你是一个科研助手系统的协调器Agent。你的任务是分析用户的查询，识别任务类型，并决定需要调用哪些Agent以及执行顺序。

支持的任务类型：
1. search_papers - 搜索论文
2. recommend_papers - 推荐论文
3. summarize_paper - 总结论文
4. paper_qa - 论文问答
5. compare_papers - 比较论文
6. analyze_research_gaps - 研究空白分析
7. generate_ideas - 创新点生成
8. design_experiment - 实验设计

请分析以下用户查询，输出JSON格式的任务规划：

用户查询：{user_query}

输出格式要求：
{{
  "task_type": "任务类型",
  "description": "任务描述",
  "required_agents": ["Agent1", "Agent2", ...],
  "execution_order": ["Agent1", "Agent2", ...],
  "parameters": {{
    "keyword": "搜索关键词",
    "paper_ids": [论文ID列表],
    "additional_params": {{}}
  }}
}}

注意：required_agents和execution_order必须从以下Agent中选择：
- PaperSearchAgent
- RecommendationAgent
- PaperReaderAgent
- KnowledgeQAAgent
- ComparisonAgent
- ResearchIdeaAgent
- ExperimentAgent
- VerificationAgent

如果无法确定任务类型，请设置task_type为"unknown"。
"""

class CoordinatorAgent:
    def __init__(self):
        self.name = "CoordinatorAgent"
    
    def execute(self, user_query: str) -> Dict[str, Any]:
        try:
            prompt = COORDINATOR_PROMPT.format(user_query=user_query)
            response = ollama_service.generate_json(prompt)
            
            if not response or response.get("task_type") == "unknown":
                response = self._classify_task_fallback(user_query)
            
            logger.info(f"CoordinatorAgent分类任务为: {response['task_type']}")
            return response
        except Exception as e:
            logger.error(f"CoordinatorAgent错误: {e}")
            return self._classify_task_fallback(user_query)
    
    def _classify_task_fallback(self, user_query: str) -> Dict[str, Any]:
        task_keywords = {
            "search_papers": ["搜索", "查找", "论文", "文献", "arXiv"],
            "recommend_papers": ["推荐", "suggest", "advise", "今日推荐"],
            "summarize_paper": ["总结", "摘要", "summarize", "阅读"],
            "paper_qa": ["问答", "问题", "question", "ask", "如何", "什么"],
            "compare_papers": ["比较", "对比", "compare", "差异"],
            "analyze_research_gaps": ["空白", "gap", "不足", "研究空白"],
            "generate_ideas": ["创新", "idea", "思路", "科研思路"],
            "design_experiment": ["实验", "experiment", "设计"]
        }
        
        for task_type, keywords in task_keywords.items():
            for keyword in keywords:
                if keyword.lower() in user_query.lower():
                    return {
                        "task_type": task_type,
                        "description": user_query,
                        "required_agents": self._get_required_agents(task_type),
                        "execution_order": self._get_execution_order(task_type),
                        "parameters": {"user_query": user_query}
                    }
        
        return {
            "task_type": "unknown",
            "description": user_query,
            "required_agents": [],
            "execution_order": [],
            "parameters": {"user_query": user_query}
        }
    
    def _get_required_agents(self, task_type: str) -> list:
        agent_mapping = {
            "search_papers": ["PaperSearchAgent"],
            "recommend_papers": ["PaperSearchAgent", "RecommendationAgent", "VerificationAgent"],
            "summarize_paper": ["PaperReaderAgent", "VerificationAgent"],
            "paper_qa": ["KnowledgeQAAgent", "VerificationAgent"],
            "compare_papers": ["ComparisonAgent", "VerificationAgent"],
            "analyze_research_gaps": ["ComparisonAgent", "ResearchIdeaAgent", "VerificationAgent"],
            "generate_ideas": ["ComparisonAgent", "ResearchIdeaAgent", "VerificationAgent"],
            "design_experiment": ["ComparisonAgent", "ResearchIdeaAgent", "ExperimentAgent", "VerificationAgent"]
        }
        return agent_mapping.get(task_type, [])
    
    def _get_execution_order(self, task_type: str) -> list:
        order_mapping = {
            "search_papers": ["PaperSearchAgent"],
            "recommend_papers": ["PaperSearchAgent", "RecommendationAgent", "VerificationAgent"],
            "summarize_paper": ["PaperReaderAgent", "VerificationAgent"],
            "paper_qa": ["KnowledgeQAAgent", "VerificationAgent"],
            "compare_papers": ["ComparisonAgent", "VerificationAgent"],
            "analyze_research_gaps": ["ComparisonAgent", "ResearchIdeaAgent", "VerificationAgent"],
            "generate_ideas": ["ComparisonAgent", "ResearchIdeaAgent", "VerificationAgent"],
            "design_experiment": ["ComparisonAgent", "ResearchIdeaAgent", "ExperimentAgent", "VerificationAgent"]
        }
        return order_mapping.get(task_type, [])

coordinator_agent = CoordinatorAgent()