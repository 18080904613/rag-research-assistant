import logging
from datetime import datetime
from database.models import AgentExecutionLog
from database.session import SessionLocal

logger = logging.getLogger(__name__)

class AgentLogger:
    def __init__(self):
        self.call_counter = {}
    
    def log_execution(self, task_id: str, agent_name: str, input_summary: str, 
                      output_summary: str, status: str, duration: float = 0.0, 
                      error_message: str = None, verification_result: dict = None):
        try:
            if task_id not in self.call_counter:
                self.call_counter[task_id] = 0
            self.call_counter[task_id] += 1
            
            db = SessionLocal()
            log = AgentExecutionLog(
                task_id=task_id,
                agent_name=agent_name,
                call_order=self.call_counter[task_id],
                input_summary=input_summary[:500] if input_summary else "",
                output_summary=output_summary[:500] if output_summary else "",
                status=status,
                duration=duration,
                error_message=error_message[:500] if error_message else None,
                verification_result=verification_result
            )
            db.add(log)
            db.commit()
            db.close()
            
            logger.info(f"Agent {agent_name} executed: status={status}, duration={duration}s")
        except Exception as e:
            logger.error(f"Failed to log agent execution: {e}")

agent_logger = AgentLogger()