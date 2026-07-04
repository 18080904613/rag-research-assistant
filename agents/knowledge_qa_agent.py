import logging
from typing import Dict, List, Any
from rag.vector_store import vector_store
from services.ollama_service import ollama_service
from services.config import config

logger = logging.getLogger(__name__)

QA_PROMPT = """
你是一个基于论文知识库的问答Agent。请根据以下检索到的论文片段回答用户的问题。

用户问题：{user_query}

检索到的论文片段：
{context}

请输出以下结构的JSON：
{{
  "answer": "完整的回答内容，在关键观点后用[1][2]等编号标注引用来源",
  "references": [
    {{
      "paper_title": "论文标题",
      "file_name": "文件名",
      "page_number": 页码,
      "section": "章节",
      "text_fragment": "原文片段",
      "score": 检索分数,
      "citation_index": 引用编号
    }}
  ],
  "has_enough_evidence": true/false
}}

要求：
1. 回答必须基于检索到的内容，不得编造信息
2. 如果没有足够的证据回答问题，将has_enough_evidence设为false，answer设为"当前论文知识库中没有足够证据回答该问题。"
3. references列表要包含所有引用的论文片段，并按在回答中出现的顺序编号
4. 语言要简洁明了
5. 回答中使用[1][2]等编号与references对应
"""

class KnowledgeQAAgent:
    def __init__(self):
        self.name = "KnowledgeQAAgent"
    
    def execute(self, user_query: str, paper_ids: List[int] = None, top_k: int = None) -> Dict[str, Any]:
        try:
            top_k = top_k or config.TOP_K_RETRIEVAL
            
            results = vector_store.search(user_query, top_k=top_k, paper_ids=paper_ids)
            
            if not results:
                return {
                    "status": "success",
                    "answer": "当前论文知识库中没有足够证据回答该问题。",
                    "references": [],
                    "has_enough_evidence": False
                }
            
            context = self._build_context(results)
            prompt = QA_PROMPT.format(user_query=user_query, context=context)
            
            response = ollama_service.generate_json(prompt)
            
            if not response or not response.get("has_enough_evidence", True):
                return {
                    "status": "success",
                    "answer": "当前论文知识库中没有足够证据回答该问题。",
                    "references": [],
                    "has_enough_evidence": False
                }
            
            answer = response.get("answer", "")
            references = response.get("references", [])
            
            if not references:
                references = self._build_default_references(results)
            
            return {
                "status": "success",
                "answer": answer,
                "references": references,
                "has_enough_evidence": True
            }
        except Exception as e:
            logger.error(f"KnowledgeQAAgent错误: {e}")
            return {
                "status": "failed",
                "answer": "当前论文知识库中没有足够证据回答该问题。",
                "references": [],
                "has_enough_evidence": False,
                "error": str(e)
            }
    
    def _build_context(self, results: List[Dict]) -> str:
        context = ""
        for i, result in enumerate(results):
            metadata = result.get("metadata", {})
            context += f"""
            [{i+1}] 论文标题: {metadata.get('paper_title', '')}
            文件名: {metadata.get('file_name', '')}
            页码: {metadata.get('page_number', '')}
            检索分数: {result.get('score', 0):.4f}
            内容: {result.get('text', '')}
            """
        return context
    
    def _build_default_references(self, results: List[Dict]) -> List[Dict]:
        references = []
        for i, result in enumerate(results):
            metadata = result.get("metadata", {})
            references.append({
                "paper_title": metadata.get("paper_title", ""),
                "file_name": metadata.get("file_name", ""),
                "page_number": metadata.get("page_number", 0),
                "section": "",
                "text_fragment": result.get("text", "")[:200],
                "score": result.get("score", 0),
                "citation_index": i + 1
            })
        return references

knowledge_qa_agent = KnowledgeQAAgent()