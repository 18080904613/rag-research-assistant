import logging
import os
import hashlib
from typing import Dict, List, Any
from rag.pdf_parser import pdf_parser
from rag.text_splitter import text_splitter
from rag.vector_store import vector_store
from services.ollama_service import ollama_service
from services.config import config
from database.session import SessionLocal
from database.models import Paper
from database.crud import create_paper, update_paper, create_paper_chunk, create_paper_summary, get_paper_summary

logger = logging.getLogger(__name__)

PAPER_READER_PROMPT = """
你是一个专业的论文阅读专家。请仔细阅读以下论文内容，并按照要求输出结构化的论文总结。

论文内容：
{paper_content}

请输出以下结构的JSON：
{{
  "research_background": "研究背景和动机，说明领域现状和存在的问题",
  "research_problem": "明确的研究问题，论文试图解决什么具体问题",
  "core_method": "核心方法的技术概述，包括关键技术路径和创新点",
  "overall_framework": "整体架构图的文字描述，各模块之间的关系和数据流",
  "retrieval_module": "检索模块的详细设计，包括索引构建、检索算法、重排序策略",
  "generation_module": "生成模块的详细设计，包括提示工程、解码策略、后处理",
  "training_method": "训练方式，包括预训练、微调、数据集构建、损失函数",
  "datasets": "使用的数据集名称、规模、来源、预处理方法",
  "baselines": "对比的基线方法，包括传统方法和最新SOTA方法",
  "evaluation_metrics": "评价指标的详细说明，包括指标定义和计算方式",
  "experimental_results": "主要实验结果，包括关键表格数据和图表分析",
  "ablation_studies": "消融实验结果，验证各组件的必要性和贡献",
  "novelty": "创新点的详细说明，与现有工作的核心区别",
  "limitations": "论文承认的局限性和未来改进方向",
  "reproducibility_challenges": "复现该论文工作可能遇到的难点和解决方案",
  "research_implications": "研究启发，对领域发展的影响和未来研究方向"
}}

要求：
1. 每个字段都要用中文详细回答，内容要具体、有依据
2. 如果论文中没有相关内容，填写"论文中未明确说明"
3. 内容要准确，严格基于论文原文，不要虚构信息
4. 语言要专业、简洁明了，避免口语化表达
5. 对于RAG相关论文，重点关注检索策略、重排序方法、生成质量优化
6. 实验结果部分尽量提取具体数值，如准确率、召回率、BLEU分数等
7. 创新点部分要明确区分论文事实和模型推测
"""

class PaperReaderAgent:
    def __init__(self):
        self.name = "PaperReaderAgent"
    
    def execute(self, paper_id: int = None, file_path: str = None, 
                text_content: str = None) -> Dict[str, Any]:
        try:
            db = SessionLocal()
            
            if text_content:
                pages = [{"page_number": 1, "text": text_content}]
                paper = None
            elif file_path:
                if not os.path.exists(file_path):
                    return {"status": "failed", "error": "文件不存在"}
                
                file_hash = self._calculate_file_hash(file_path)
                
                existing = db.query(Paper).filter(Paper.file_hash == file_hash).first()
                if existing:
                    summary = get_paper_summary(db, existing.id)
                    summary_data = summary.summary_data if summary else self._default_summary()
                    return {"status": "success", "message": "文件已存在", "paper_id": existing.id, "summary": summary_data}
                
                pages = pdf_parser.extract_text_by_page(file_path)
                
                if not pages or not any(page.get("text") for page in pages):
                    return {"status": "failed", "error": "PDF无文本内容，请确保不是扫描版PDF"}
                
                file_name = os.path.basename(file_path)
                
                paper = create_paper(db, {
                    "title": file_name.replace(".pdf", ""),
                    "authors": "",
                    "abstract": "",
                    "pdf_local_path": file_path,
                    "file_hash": file_hash
                })
            elif paper_id:
                paper = db.query(Paper).filter(Paper.id == paper_id).first()
                
                if not paper:
                    return {"status": "failed", "error": "论文不存在"}
                
                if paper.pdf_local_path and os.path.exists(paper.pdf_local_path):
                    pages = pdf_parser.extract_text_by_page(paper.pdf_local_path)
                elif paper.abstract:
                    pages = [{"page_number": 1, "text": paper.abstract}]
                else:
                    return {"status": "failed", "error": "无法获取论文内容"}
            else:
                return {"status": "failed", "error": "未提供论文信息"}
            
            if not pages:
                db.close()
                return {"status": "failed", "error": "无法解析论文内容"}
            
            logger.info(f"PaperReaderAgent解析了 {len(pages)} 页")
            
            summary = self._generate_summary(pages)
            
            if paper:
                create_paper_summary(db, paper.id, summary)
                
                if file_path:
                    chunks = text_splitter.split_pages(pages)
                    
                    documents = []
                    for chunk in chunks:
                        chunk_id = f"paper_{paper.id}_chunk_{chunk['chunk_index']}"
                        
                        create_paper_chunk(db, {
                            "paper_id": paper.id,
                            "chunk_id": chunk_id,
                            "text": chunk["text"],
                            "page_number": chunk["page_number"],
                            "chunk_index": chunk["chunk_index"],
                            "word_count": chunk["word_count"]
                        })
                        
                        documents.append({
                            "paper_id": paper.id,
                            "paper_title": paper.title,
                            "file_name": file_name if file_path else "",
                            "file_path": file_path or "",
                            "page_number": chunk["page_number"],
                            "chunk_id": chunk_id,
                            "text": chunk["text"]
                        })
                    
                    if documents:
                        vector_store.add_documents(documents)
                        update_paper(db, paper.id, {"is_indexed": True})
            
            db.close()
            
            logger.info(f"PaperReaderAgent完成，论文ID: {paper.id if paper else 'N/A'}")
            
            return {
                "status": "success",
                "summary": summary,
                "page_count": len(pages),
                "paper_id": paper.id if paper else None
            }
        except Exception as e:
            logger.error(f"PaperReaderAgent错误: {e}")
            return {
                "status": "failed",
                "summary": {},
                "error": str(e)
            }
    
    def _generate_summary(self, pages: List[Dict]) -> Dict[str, Any]:
        all_text = "\n\n".join([page["text"] for page in pages])
        
        if len(all_text) <= 5000:
            return self._generate_direct_summary(all_text)
        else:
            return self._generate_hierarchical_summary(pages)
    
    def _generate_direct_summary(self, text: str) -> Dict[str, Any]:
        prompt = PAPER_READER_PROMPT.format(paper_content=text)
        response = ollama_service.generate_json(prompt)
        
        if not response:
            return self._default_summary()
        
        return response
    
    def _generate_hierarchical_summary(self, pages: List[Dict]) -> Dict[str, Any]:
        chunks = text_splitter.split_pages(pages)
        
        local_summaries = []
        for i, chunk in enumerate(chunks):
            if i % 3 == 0:
                prompt = PAPER_READER_PROMPT.format(paper_content=chunk["text"])
                summary = ollama_service.generate_json(prompt)
                if summary:
                    local_summaries.append(summary)
        
        if not local_summaries:
            return self._default_summary()
        
        combined_text = "\n\n".join([str(s) for s in local_summaries])
        final_prompt = PAPER_READER_PROMPT.format(paper_content=combined_text)
        
        final_summary = ollama_service.generate_json(final_prompt)
        
        return final_summary if final_summary else self._default_summary()
    
    def _default_summary(self) -> Dict[str, Any]:
        return {
            "research_background": "论文中未明确说明",
            "research_problem": "论文中未明确说明",
            "core_method": "论文中未明确说明",
            "overall_framework": "论文中未明确说明",
            "retrieval_module": "论文中未明确说明",
            "generation_module": "论文中未明确说明",
            "training_method": "论文中未明确说明",
            "datasets": "论文中未明确说明",
            "baselines": "论文中未明确说明",
            "evaluation_metrics": "论文中未明确说明",
            "experimental_results": "论文中未明确说明",
            "ablation_studies": "论文中未明确说明",
            "novelty": "论文中未明确说明",
            "limitations": "论文中未明确说明",
            "reproducibility_challenges": "论文中未明确说明",
            "research_implications": "论文中未明确说明"
        }
    
    def _calculate_file_hash(self, file_path: str) -> str:
        hash_md5 = hashlib.md5()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(8192), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()

paper_reader_agent = PaperReaderAgent()