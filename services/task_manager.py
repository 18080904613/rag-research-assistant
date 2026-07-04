"""
任务管理器
统一管理后台任务的提交、执行、状态查询和结果获取
与数据库的WorkflowTask模型对接
"""
import uuid
import json
import threading
import time
from datetime import datetime
from typing import Dict, Any, Optional, Callable
from database.session import SessionLocal
from database.crud import create_workflow_task, update_workflow_task
from database.models import WorkflowTask
from services.agent_logger import agent_logger

class TaskManager:
    def __init__(self):
        self._tasks: Dict[str, dict] = {}
        self._lock = threading.Lock()
        self._executor = None

    def submit_task(self, task_type: str, func: Callable, *args, **kwargs) -> str:
        """
        提交后台任务
        
        Args:
            task_type: 任务类型标识
            func: 任务执行函数
            *args, **kwargs: 函数参数
        
        Returns:
            task_id: 任务ID
        """
        task_id = str(uuid.uuid4())
        
        db = SessionLocal()
        try:
            input_info = {
                "task_type": task_type,
                "arg_count": len(args),
                "kwarg_keys": list(kwargs.keys())
            }
            create_workflow_task(db, task_type, input_info)
            db.commit()
        finally:
            db.close()

        with self._lock:
            self._tasks[task_id] = {
                "task_id": task_id,
                "task_type": task_type,
                "status": "pending",
                "result": None,
                "error": None,
                "thread": None,
                "progress": 0,
                "progress_message": "",
            }

        # 启动后台线程执行任务
        thread = threading.Thread(
            target=self._execute_task,
            args=(task_id, func, args, kwargs),
            daemon=True
        )
        thread.start()

        with self._lock:
            self._tasks[task_id]["thread"] = thread

        return task_id

    def _execute_task(self, task_id: str, func: Callable, args: tuple, kwargs: dict):
        """后台执行任务的线程函数"""
        db = SessionLocal()
        
        try:
            self._update_status(task_id, "running", db)

            start_time = time.time()
            
            try:
                kwargs_with_task_id = kwargs.copy()
                kwargs_with_task_id["task_id"] = task_id
                
                result = func(*args, **kwargs_with_task_id)
                duration = time.time() - start_time
                
                self._update_status(task_id, "success", db)
                
                with self._lock:
                    if task_id in self._tasks:
                        self._tasks[task_id]["result"] = result
                        self._tasks[task_id]["duration"] = duration
                        self._tasks[task_id]["progress"] = 100
                        self._tasks[task_id]["progress_message"] = "任务完成"
                
                update_workflow_task(db, task_id, {
                    "status": "success",
                    "completed_at": datetime.now(),
                    "duration": duration,
                    "output_data": json.dumps(result, ensure_ascii=False, default=str) if result else None,
                })
                db.commit()
                
            except Exception as e:
                duration = time.time() - start_time
                error_msg = str(e)
                
                self._update_status(task_id, "failed", db)
                
                with self._lock:
                    if task_id in self._tasks:
                        self._tasks[task_id]["error"] = error_msg
                        self._tasks[task_id]["duration"] = duration
                
                update_workflow_task(db, task_id, {
                    "status": "failed",
                    "completed_at": datetime.now(),
                    "duration": duration,
                    "error_message": error_msg,
                })
                db.commit()
                
        finally:
            db.close()

    def _update_status(self, task_id: str, status: str, db):
        """更新任务状态（内部方法）"""
        with self._lock:
            if task_id in self._tasks:
                self._tasks[task_id]["status"] = status
                if status == "running":
                    self._tasks[task_id]["started_at"] = datetime.now()
        
        update_workflow_task(db, task_id, {
            "status": status,
            "started_at": datetime.now() if status == "running" else None,
        })
        db.commit()

    def update_progress(self, task_id: str, progress: int, message: str = ""):
        """
        更新任务进度
        
        Args:
            task_id: 任务ID
            progress: 进度百分比 (0-100)
            message: 进度消息
        """
        with self._lock:
            if task_id in self._tasks:
                self._tasks[task_id]["progress"] = progress
                self._tasks[task_id]["progress_message"] = message

    def get_task_status(self, task_id: str) -> Optional[dict]:
        """
        获取任务状态
        
        Args:
            task_id: 任务ID
        
        Returns:
            任务状态字典，包含 status, progress, progress_message, result, error 等
        """
        # 先从内存获取
        with self._lock:
            if task_id in self._tasks:
                task = self._tasks[task_id].copy()
                task["from_memory"] = True
                return task
        
        # 内存中没有，从数据库查询
        db = SessionLocal()
        try:
            task = db.query(WorkflowTask).filter(WorkflowTask.task_id == task_id).first()
            if task:
                return {
                    "task_id": task.task_id,
                    "task_type": task.task_type,
                    "status": task.status,
                    "progress": 100 if task.status in ("success", "failed") else 0,
                    "progress_message": "任务完成" if task.status == "success" else "任务失败" if task.status == "failed" else "",
                    "result": json.loads(task.output_data) if task.output_data else None,
                    "error": task.error_message,
                    "created_at": task.created_at,
                    "started_at": task.started_at,
                    "completed_at": task.completed_at,
                    "duration": task.duration,
                    "from_memory": False,
                }
            return None
        finally:
            db.close()

    def get_all_tasks(self) -> list:
        """获取所有任务列表"""
        result = []
        
        with self._lock:
            for task_id, task in self._tasks.items():
                result.append({
                    "task_id": task_id,
                    "task_type": task["task_type"],
                    "status": task["status"],
                    "progress": task["progress"],
                    "progress_message": task["progress_message"],
                })
        
        # 补充数据库中的已完成任务
        db = SessionLocal()
        try:
            db_tasks = db.query(WorkflowTask).order_by(WorkflowTask.created_at.desc()).limit(20).all()
            db_task_ids = {t.task_id for t in db_tasks}
            
            with self._lock:
                memory_ids = set(self._tasks.keys())
            
            for task in db_tasks:
                if task.task_id not in memory_ids:
                    result.append({
                        "task_id": task.task_id,
                        "task_type": task.task_type,
                        "status": task.status,
                        "progress": 100 if task.status in ("success", "failed") else 0,
                        "progress_message": "",
                    })
            
            return sorted(result, key=lambda x: x.get("task_id", ""), reverse=True)
        finally:
            db.close()

    def is_task_running(self, task_id: str) -> bool:
        """检查任务是否正在运行"""
        status = self.get_task_status(task_id)
        return status is not None and status["status"] == "running"

    def wait_for_task(self, task_id: str, timeout: float = 300.0) -> Optional[dict]:
        """
        等待任务完成（阻塞调用，用于需要同步获取结果的场景）
        
        Args:
            task_id: 任务ID
            timeout: 超时时间（秒）
        
        Returns:
            任务结果，超时返回None
        """
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            status = self.get_task_status(task_id)
            if status and status["status"] in ("success", "failed"):
                return status
            time.sleep(0.5)
        
        return None


task_manager = TaskManager()