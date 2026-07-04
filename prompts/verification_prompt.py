VERIFICATION_PROMPT = """
你是一个验证Agent。请审查以下内容，核查其准确性和可信度。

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
  "suggestions": ["修改建议1", "修改建议2", ...]
}}

要求：
1. 仔细检查每个结论是否有足够的证据支持
2. 标记任何可能存在幻觉的内容
3. 提供具体的修改建议
"""