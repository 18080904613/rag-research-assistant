import logging
from typing import Dict, Any
from services.ollama_service import ollama_service

logger = logging.getLogger(__name__)

VERIFICATION_PROMPT = """
你是一个专业的学术内容验证专家。请严格审查以下内容，核查其准确性、可信度和逻辑一致性。

待核查内容：
{content_to_verify}

相关证据来源（如果有）：
{evidence}

请输出以下结构的JSON：
{{
  "verification_status": "核查状态（verified/partial/failed）",
  "confidence_level": "可信度等级（高/中/低）",
  "verified_content": ["已验证的内容1", "已验证的内容2", ...],
  "insufficient_evidence": ["证据不足的内容1", "证据不足的内容2", ...],
  "potential_hallucinations": ["可能存在幻觉的内容1", "可能存在幻觉的内容2", ...],
  "logical_inconsistencies": ["逻辑不一致的内容1", "逻辑不一致的内容2", ...],
  "suggestions": ["修改建议1", "修改建议2", ...],
  "additional_research_needed": ["需要进一步研究的问题1", "需要进一步研究的问题2", ...]
}}

核查标准：
1. 准确性检查：检查每个结论是否有足够的证据支持，是否与证据一致
2. 幻觉检测：识别任何可能虚构的内容，特别是没有证据支持的具体数据和事实
3. 逻辑一致性：检查论点之间是否存在矛盾或不一致
4. 完整性检查：检查是否遗漏重要信息或关键步骤
5. 创新性评估：评估创新点的新颖性和可行性

要求：
1. 仔细检查每个结论，不遗漏任何细节
2. 对于研究思路，重点关注创新点的可行性和与现有工作的区别
3. 对于实验方案，重点关注实验设计的严谨性和指标选择的合理性
4. 标记任何可能存在幻觉的内容，并说明原因
5. 提供具体、可操作的修改建议
6. 语言要专业、客观，避免主观臆断
7. 如果存在证据冲突，明确指出冲突点
8. 对于RAG相关研究，特别关注检索-生成一致性和事实准确性
9. 如果发现严重问题，给出具体的改进方向
10. 最后总结需要进一步研究的问题
"""

class VerificationAgent:
    def __init__(self):
        self.name = "VerificationAgent"
    
    def execute(self, content_to_verify: Dict, evidence: str = "") -> Dict[str, Any]:
        try:
            content_text = str(content_to_verify)
            prompt = VERIFICATION_PROMPT.format(
                content_to_verify=content_text,
                evidence=evidence
            )
            
            response = ollama_service.generate_json(prompt)
            
            if not response:
                return {
                    "status": "success",
                    "verification_result": self._default_result()
                }
            
            if "verification_status" not in response:
                response["verification_status"] = "partial"
            if "confidence_level" not in response:
                response["confidence_level"] = "中"
            
            return {
                "status": "success",
                "verification_result": response
            }
        except Exception as e:
            logger.error(f"VerificationAgent错误: {e}")
            return {
                "status": "failed",
                "verification_result": self._default_result(),
                "error": str(e)
            }
    
    def _default_result(self) -> Dict[str, Any]:
        return {
            "verification_status": "partial",
            "confidence_level": "中",
            "verified_content": [],
            "insufficient_evidence": [],
            "potential_hallucinations": [],
            "logical_inconsistencies": [],
            "suggestions": ["验证过程出错"],
            "additional_research_needed": []
        }

verification_agent = VerificationAgent()