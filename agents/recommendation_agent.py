import logging
from typing import Dict, List, Any
import numpy as np
from datetime import datetime, timedelta
from database.session import SessionLocal
from database.crud import get_all_user_interests, create_recommendation
from services.ollama_service import ollama_service
from services.config import config

logger = logging.getLogger(__name__)

RECOMMENDATION_PROMPT = """
你是一个专业的学术论文推荐专家。请根据以下论文信息和用户研究兴趣，生成一份详细的论文推荐分析。

论文标题：{title}
论文摘要：{abstract}
论文分类：{categories}
论文作者：{authors}

用户研究兴趣：{interests}

请输出JSON格式：
{{
    "chinese_summary": "详细的中文摘要，包括研究背景、方法、主要贡献",
    "main_research_question": "论文试图解决的核心研究问题",
    "core_contribution": "论文的核心贡献和创新点",
    "key_findings": ["关键发现1", "关键发现2", "关键发现3"],
    "recommendation_reason": "为什么推荐这篇论文，具体理由",
    "relation_to_user": "与用户研究方向的具体关系",
    "potential_value": "这篇论文对用户研究的潜在价值",
    "suggested_next_steps": ["建议的下一步研究方向1", "建议的下一步研究方向2"],
    "tags": ["研究标签1", "研究标签2", "研究标签3"]
}}

要求：
1. 中文摘要要详细，涵盖研究背景、方法和贡献
2. 推荐理由要具体，说明论文与用户兴趣的相关性
3. 潜在价值部分要说明论文如何帮助用户的研究
4. 标签要准确反映论文的研究主题
5. 语言要专业、清晰，避免模糊表述
6. 如果论文与用户兴趣相关性较低，也要客观说明
"""

class RecommendationAgent:
    def __init__(self):
        self.name = "RecommendationAgent"
    
    def execute(self, user_interests: List[Dict] = None, limit: int = None, 
                days: int = 7) -> Dict[str, Any]:
        try:
            limit = limit or config.DAILY_RECOMMENDATION_COUNT
            
            db = SessionLocal()
            
            if not user_interests:
                user_interests = []
                interests = get_all_user_interests(db)
                for interest in interests:
                    user_interests.append({"name": interest.name, "weight": interest.weight})
            
            if not user_interests:
                user_interests = config.DEFAULT_INTERESTS
            
            interests_text = "\n".join([f"- {i['name']} (权重: {i['weight']})" for i in user_interests])
            
            from database.models import Paper
            date_limit = datetime.now() - timedelta(days=days)
            papers = db.query(Paper).filter(
                Paper.abstract.isnot(None),
                Paper.submitted_date >= date_limit
            ).all()
            
            if not papers:
                return {"status": "success", "recommendations": [], "message": "未找到近期论文"}
            
            logger.info(f"RecommendationAgent获取到 {len(papers)} 篇论文")
            
            interest_embeddings = []
            for interest in user_interests:
                embedding = ollama_service.embed(interest["name"])
                if embedding:
                    interest_embeddings.append((embedding, interest["weight"]))
            
            recommendations = []
            for paper in papers:
                paper_text = f"{paper.title} {paper.abstract} {paper.categories}"
                paper_embedding = ollama_service.embed(paper_text)
                
                if not paper_embedding or not interest_embeddings:
                    continue
                
                embedding_similarity = self._calculate_similarity(paper_embedding, interest_embeddings)
                keyword_score = self._calculate_keyword_score(paper, user_interests)
                freshness_score = self._calculate_freshness_score(paper.submitted_date)
                
                final_score = (
                    0.5 * embedding_similarity +
                    0.3 * keyword_score +
                    0.2 * freshness_score
                )
                
                prompt = RECOMMENDATION_PROMPT.format(
                    title=paper.title,
                    abstract=paper.abstract[:500],
                    categories=paper.categories or "",
                    authors=paper.authors or "",
                    interests=interests_text
                )
                
                recommendation_data = ollama_service.generate_json(prompt)
                
                if not recommendation_data:
                    recommendation_data = {
                        "chinese_summary": "未能生成中文摘要",
                        "main_research_question": "论文中未明确说明",
                        "core_contribution": "论文中未明确说明",
                        "key_findings": [],
                        "recommendation_reason": "与用户研究兴趣相关",
                        "relation_to_user": "相关",
                        "potential_value": "有待进一步分析",
                        "suggested_next_steps": [],
                        "tags": []
                    }
                
                recommendation_data["paper_id"] = paper.id
                recommendation_data["title"] = paper.title
                recommendation_data["authors"] = paper.authors
                recommendation_data["submitted_date"] = paper.submitted_date.isoformat() if paper.submitted_date else ""
                recommendation_data["paper_url"] = paper.paper_url
                recommendation_data["pdf_url"] = paper.pdf_url
                
                recommendations.append({
                    "paper_id": paper.id,
                    "paper": paper,
                    "recommendation_data": recommendation_data,
                    "score": final_score,
                    "embedding_similarity": embedding_similarity,
                    "keyword_score": keyword_score,
                    "freshness_score": freshness_score
                })
            
            recommendations.sort(key=lambda x: x["score"], reverse=True)
            
            top_recommendations = recommendations[:limit]
            
            for rec in top_recommendations:
                create_recommendation(
                    db,
                    paper_id=rec["paper_id"],
                    recommendation_data=rec["recommendation_data"],
                    score=rec["score"],
                    embedding_similarity=rec["embedding_similarity"],
                    keyword_match_score=rec["keyword_score"],
                    freshness_score=rec["freshness_score"]
                )
            
            db.close()
            
            logger.info(f"RecommendationAgent完成，生成 {len(top_recommendations)} 条推荐")
            
            return {
                "status": "success",
                "recommendations": top_recommendations,
                "total_papers": len(papers)
            }
        except Exception as e:
            logger.error(f"RecommendationAgent错误: {e}")
            return {
                "status": "failed",
                "recommendations": [],
                "error": str(e)
            }
    
    def _calculate_similarity(self, paper_embedding: List[float], 
                              interest_embeddings: List[tuple]) -> float:
        if not paper_embedding or not interest_embeddings:
            return 0.0
        
        paper_vec = np.array(paper_embedding)
        total_sim = 0.0
        total_weight = 0.0
        
        for emb, weight in interest_embeddings:
            if emb:
                interest_vec = np.array(emb)
                norm = np.linalg.norm(paper_vec) * np.linalg.norm(interest_vec)
                if norm > 0:
                    sim = np.dot(paper_vec, interest_vec) / norm
                    total_sim += sim * weight
                    total_weight += weight
        
        return total_sim / total_weight if total_weight > 0 else 0.0
    
    def _calculate_keyword_score(self, paper, interests: List[Dict]) -> float:
        paper_text = f"{paper.title} {paper.abstract} {paper.categories}".lower()
        score = 0.0
        
        for interest in interests:
            keyword = interest["name"].lower()
            weight = interest.get("weight", 1.0)
            
            if keyword in paper_text:
                score += weight * (paper_text.count(keyword) * 0.2 + 1)
        
        return min(score / len(interests), 1.0) if interests else 0.0
    
    def _calculate_freshness_score(self, submitted_date) -> float:
        if not submitted_date:
            return 0.5
        
        days_old = (datetime.now() - submitted_date).days
        if days_old <= 7:
            return 1.0
        elif days_old <= 30:
            return 0.7
        elif days_old <= 90:
            return 0.4
        else:
            return 0.1

recommendation_agent = RecommendationAgent()