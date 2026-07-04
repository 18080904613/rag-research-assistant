"""
论文处理后台任务
封装PDF上传后的完整处理流程
"""
import os
import hashlib
import time
from database.session import SessionLocal
from database.crud import (
    get_paper_by_file_hash,
    create_paper,
    get_paper_summary,
    create_paper_summary
)
from agents.paper_reader_agent import paper_reader_agent
from rag.text_splitter import text_splitter
from rag.pdf_parser import pdf_parser
from services.config import config
from services.task_manager import task_manager


def process_uploaded_paper(file_name: str, file_content: bytes, task_id: str = None) -> dict:
    """
    后台处理上传的论文
    
    Args:
        file_name: 文件名
        file_content: 文件内容（bytes）
        task_id: 任务ID（用于更新进度）
    
    Returns:
        处理结果字典
    """
    result = {
        "status": "success",
        "file_name": file_name,
        "page_count": 0,
        "chunk_count": 0,
        "paper_id": None,
        "total_time": 0,
        "error": "",
    }
    
    process_start_time = time.time()
    
    try:
        file_hash = hashlib.md5(file_content).hexdigest()

        db = SessionLocal()
        try:
            # 检查重复
            existing = get_paper_by_file_hash(db, file_hash)
            if existing:
                result["status"] = "skipped"
                result["error"] = "文件已存在"
                return result

            # Stage 1: 保存文件
            if task_id:
                task_manager.update_progress(task_id, 10, "保存文件")
            save_path = os.path.join(config.UPLOAD_DIRECTORY, file_name)
            with open(save_path, "wb") as f:
                f.write(file_content)

            # Stage 2: PDF解析
            if task_id:
                task_manager.update_progress(task_id, 25, "PDF解析")
            pages = pdf_parser.extract_text_by_page(save_path)
            if not pages:
                result["status"] = "failed"
                result["error"] = "无法提取文本（可能是扫描版PDF）"
                os.remove(save_path)
                return result
            page_count = len(pages)
            result["page_count"] = page_count

            # Stage 3: 文本清洗
            if task_id:
                task_manager.update_progress(task_id, 35, "文本清洗")

            # Stage 4: 创建论文记录
            if task_id:
                task_manager.update_progress(task_id, 50, "创建论文记录")
            paper = create_paper(db, {
                "title": file_name.replace(".pdf", ""),
                "authors": "未知",
                "abstract": pages[0]["text"][:500] + "..." if len(pages[0]["text"]) > 500 else pages[0]["text"],
                "pdf_local_path": save_path,
                "file_hash": file_hash,
                "source": "upload"
            })
            result["paper_id"] = paper.id

            # Stage 5-7: 文本切分 + 向量化 + 写入知识库 + 生成总结
            if task_id:
                task_manager.update_progress(task_id, 70, "文本切分与向量化")
            paper_result = paper_reader_agent.execute(paper_id=paper.id, file_path=save_path)
            
            chunk_count = len(text_splitter.split_pages(pages))
            result["chunk_count"] = chunk_count

            if task_id:
                task_manager.update_progress(task_id, 90, "生成总结")

            if paper_result["status"] != "success":
                result["status"] = "partial"
                result["error"] = paper_result.get("error", "总结生成失败")
            
            if task_id:
                task_manager.update_progress(task_id, 100, "处理完成")

            db.commit()

        finally:
            db.close()

    except Exception as e:
        result["status"] = "failed"
        result["error"] = str(e)

    result["total_time"] = time.time() - process_start_time
    return result