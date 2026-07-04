"""
FastAPI后台任务服务
提供任务提交、状态查询的REST API接口
"""
import json
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any

# 需要在FastAPI启动前延迟导入
task_manager = None

app = FastAPI(title="后台任务服务", version="1.0")


class TaskSubmitRequest(BaseModel):
    task_type: str
    func_path: str
    args: Optional[list] = []
    kwargs: Optional[dict] = {}


class TaskStatusResponse(BaseModel):
    task_id: str
    task_type: str
    status: str
    progress: int
    progress_message: str
    result: Optional[Any] = None
    error: Optional[str] = None
    from_memory: bool = False


@app.post("/api/tasks/submit", response_model=dict)
async def submit_task(request: TaskSubmitRequest):
    """提交后台任务"""
    global task_manager
    if task_manager is None:
        raise HTTPException(status_code=500, detail="任务管理器未初始化")

    try:
        # 动态导入函数
        module_path, func_name = request.func_path.rsplit(".", 1)
        import importlib
        module = importlib.import_module(module_path)
        func = getattr(module, func_name)

        # 提交任务
        task_id = task_manager.submit_task(
            task_type=request.task_type,
            func=func,
            *request.args,
            **request.kwargs
        )

        return {"task_id": task_id, "status": "pending"}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"提交任务失败: {str(e)}")


@app.get("/api/tasks/{task_id}", response_model=TaskStatusResponse)
async def get_task_status(task_id: str):
    """获取任务状态"""
    global task_manager
    if task_manager is None:
        raise HTTPException(status_code=500, detail="任务管理器未初始化")

    status = task_manager.get_task_status(task_id)
    if status is None:
        raise HTTPException(status_code=404, detail="任务不存在")

    return status


@app.get("/api/tasks", response_model=list)
async def get_all_tasks():
    """获取所有任务列表"""
    global task_manager
    if task_manager is None:
        raise HTTPException(status_code=500, detail="任务管理器未初始化")

    return task_manager.get_all_tasks()


@app.put("/api/tasks/{task_id}/progress")
async def update_task_progress(task_id: str, progress: int, message: str = ""):
    """更新任务进度"""
    global task_manager
    if task_manager is None:
        raise HTTPException(status_code=500, detail="任务管理器未初始化")

    task_manager.update_progress(task_id, progress, message)
    return {"message": "进度已更新"}


@app.get("/api/health")
async def health_check():
    """健康检查"""
    return {"status": "ok"}


def init_task_manager(manager):
    """初始化任务管理器"""
    global task_manager
    task_manager = manager


def run_server(host: str = "127.0.0.1", port: int = 8000):
    """启动FastAPI服务器"""
    import uvicorn
    uvicorn.run(app, host=host, port=port)