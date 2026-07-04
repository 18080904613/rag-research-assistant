from apscheduler.schedulers.background import BackgroundScheduler
from workflows.daily_recommendation import daily_recommendation_workflow
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler()

def run_daily_recommendation():
    logger.info("Starting daily recommendation task")
    
    try:
        initial_state = {
            "task_id": "daily_rec_" + str(hash(str(datetime.now()))),
            "task_type": "recommend_papers",
            "user_query": "每日论文推荐",
            "selected_paper_ids": [],
            "retrieved_documents": [],
            "paper_summaries": {},
            "comparison_result": {},
            "research_ideas": [],
            "experiment_plan": {},
            "verification_result": {},
            "agent_logs": [],
            "errors": [],
            "final_answer": ""
        }
        
        result = daily_recommendation_workflow.invoke(initial_state)
        
        for log in result["agent_logs"]:
            logger.info(f"{log['agent_name']}: {log['output_summary']}")
        
        logger.info("Daily recommendation task completed")
    except Exception as e:
        logger.error(f"Daily recommendation task failed: {e}")

def start_scheduler():
    scheduler.add_job(
        run_daily_recommendation,
        trigger="cron",
        hour=9,
        minute=0,
        id="daily_recommendation"
    )
    
    scheduler.start()
    logger.info("Scheduler started")

def stop_scheduler():
    scheduler.shutdown()
    logger.info("Scheduler stopped")