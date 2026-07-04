import logging
from typing import Dict, Any
from services.ollama_service import ollama_service

logger = logging.getLogger(__name__)

EXPERIMENT_PROMPT = """
你是一个专业的实验设计专家。请根据以下创新点信息，设计一套完整、严谨、可复现的实验方案。

创新点信息：
{idea_info}

请输出以下结构的JSON：
{{
  "research_hypothesis": "明确的研究假设，说明预期发现",
  "task_definition": "任务定义，包括输入输出格式、评价标准",
  "datasets": "数据集选择及预处理方法，包括数据集来源、规模、划分方式",
  "baselines": "对比的基线方法，包括传统方法和最新SOTA方法",
  "model_structure": "模型结构设计，包括各模块的技术选型和参数设置",
  "training_process": "训练流程，包括优化器、学习率、batch size、训练轮数、损失函数",
  "retrieval_metrics": ["检索指标1", "检索指标2", ...],
  "generation_metrics": ["生成指标1", "生成指标2", ...],
  "ablation_experiments": ["消融实验1的设计和目的", "消融实验2的设计和目的", ...],
  "comparison_experiments": ["对比实验1的设计和目的", "对比实验2的设计和目的", ...],
  "sensitivity_analysis": ["敏感性实验1的参数范围", "敏感性实验2的参数范围", ...],
  "hyperparameter_range": {{
    "param1": "范围和默认值",
    "param2": "范围和默认值"
  }},
  "computational_resources": "计算资源需求，包括GPU型号、显存要求、训练时间预估",
  "experiment_steps": ["步骤1的详细描述", "步骤2的详细描述", ...],
  "expected_phenomena": "预期实验现象，说明关键指标的预期变化趋势",
  "risks_and_backups": ["风险1及备选方案", "风险2及备选方案"]
}}

要求：
1. 实验方案要具体、可行、可复现
2. 指标选择要合理，涵盖检索质量和生成质量两个维度
3. 消融实验要全面，验证每个创新组件的必要性
4. 对比实验要充分，选择代表性的基线方法
5. 敏感性分析要考虑关键超参数的影响
6. 计算资源估算要合理，符合实际情况
7. 风险评估要全面，提供备选方案
8. 语言要专业、清晰，避免模糊表述
9. 对于RAG相关研究，重点关注检索准确性和生成一致性的权衡
10. 实验步骤要详细，确保他人可以复现实验结果
"""

class ExperimentAgent:
    def __init__(self):
        self.name = "ExperimentAgent"
    
    def execute(self, idea_info: Dict) -> Dict[str, Any]:
        try:
            if not idea_info:
                return {"status": "failed", "error": "未提供创新点信息"}
            
            idea_text = str(idea_info)
            prompt = EXPERIMENT_PROMPT.format(idea_info=idea_text)
            
            response = ollama_service.generate_json(prompt)
            
            if not response:
                return {
                    "status": "success",
                    "experiment_plan": self._default_plan()
                }
            
            return {
                "status": "success",
                "experiment_plan": response
            }
        except Exception as e:
            logger.error(f"ExperimentAgent错误: {e}")
            return {
                "status": "failed",
                "experiment_plan": {},
                "error": str(e)
            }
    
    def _default_plan(self) -> Dict[str, Any]:
        return {
            "research_hypothesis": "论文中未明确说明",
            "task_definition": "论文中未明确说明",
            "datasets": "论文中未明确说明",
            "baselines": "论文中未明确说明",
            "model_structure": "论文中未明确说明",
            "training_process": "论文中未明确说明",
            "retrieval_metrics": [],
            "generation_metrics": [],
            "ablation_experiments": [],
            "comparison_experiments": [],
            "sensitivity_analysis": [],
            "hyperparameter_range": {},
            "computational_resources": "论文中未明确说明",
            "experiment_steps": [],
            "expected_phenomena": "论文中未明确说明",
            "risks_and_backups": []
        }

experiment_agent = ExperimentAgent()