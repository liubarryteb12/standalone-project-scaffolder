"""
任务状态机与断点检查点内聚模块 (core/fsm_checkpoint.py)
职责：
1. 管理任务生命周期状态转移 (StateMachine / TaskStatus)；
2. 阶段性原子持久化断点快照 (CheckpointManager)，基于 .tmp.<pid>.<uuid> + fsync + os.replace 原子覆写。
"""
import os
import json
import time
import uuid
import logging
from typing import Dict, Any, Optional, List

from core.tasklist import SubTaskStatus

logger = logging.getLogger(__name__)

# 状态枚举唯一权威实现在 core/tasklist.SubTaskStatus，此处保留 TaskStatus 兼容别名。
# 注意：tasklist 不反向导入本模块，不存在循环导入。
TaskStatus = SubTaskStatus


class StateMachine:
    # 状态合法转移表
    TRANSITIONS = {
        TaskStatus.PENDING: [TaskStatus.RUNNING, TaskStatus.FAILED],
        TaskStatus.RUNNING: [TaskStatus.AWAITING_APPROVAL, TaskStatus.COMPLETED, TaskStatus.FAILED],
        TaskStatus.AWAITING_APPROVAL: [TaskStatus.RUNNING, TaskStatus.FAILED],
        TaskStatus.COMPLETED: [],
        TaskStatus.FAILED: []
    }

    def __init__(self, task_id: str, initial_state: TaskStatus = TaskStatus.PENDING):
        self.task_id = task_id
        self.current_state = initial_state

    def transition_to(self, new_state: SubTaskStatus) -> bool:
        allowed = self.TRANSITIONS.get(self.current_state, [])
        if new_state not in allowed:
            raise ValueError(
                f"非法状态转移：任务 [{self.task_id}] 无法从 {self.current_state.value} 变为 {new_state.value}"
            )
        self.current_state = new_state
        return True


class CheckpointManager:
    def __init__(self, checkpoint_dir: Optional[str] = None):
        if checkpoint_dir is None:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            checkpoint_dir = os.path.join(base_dir, "storage", "checkpoints")
        self.checkpoint_dir = checkpoint_dir
        os.makedirs(self.checkpoint_dir, exist_ok=True)

    def _get_path(self, task_id: str) -> str:
        return os.path.join(self.checkpoint_dir, f"{task_id}.ckpt.json")

    def save_checkpoint(
        self,
        task_id: str,
        current_step: str,
        task_status: str,
        context_data: Dict[str, Any],
        completed_steps: list
    ) -> str:
        """原子持久化任务当前状态快照（防断电与强杀产生损坏文件）"""
        snapshot = {
            "task_id": task_id,
            "saved_at": int(time.time() * 1000),
            "current_step": current_step,
            "task_status": task_status,
            "completed_steps": completed_steps,
            "context_data": context_data
        }
        path = self._get_path(task_id)
        tmp_path = f"{path}.tmp.{os.getpid()}.{uuid.uuid4().hex[:8]}"
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(snapshot, f, ensure_ascii=False, indent=2)
            f.flush()
            os.fsync(f.fileno())
        os.replace(tmp_path, path)
        logger.info(f"[Checkpoint] 已原子覆写任务 [{task_id}] 断点快照: 步骤={current_step}, 状态={task_status}")
        return path

    def load_checkpoint(self, task_id: str) -> Optional[Dict[str, Any]]:
        """从磁盘加载最近的断点快照"""
        path = self._get_path(task_id)
        if not os.path.exists(path):
            logger.warning(f"[Checkpoint] 未找到任务 [{task_id}] 的检查点文件: {path}")
            return None
        with open(path, "r", encoding="utf-8") as f:
            snapshot = json.load(f)
        logger.info(f"[Checkpoint] 成功加载任务 [{task_id}] 的历史断点: 上次停在步骤={snapshot.get('current_step')}")
        return snapshot

    def delete_checkpoint(self, task_id: str) -> bool:
        """任务终态完成后清理断点快照"""
        path = self._get_path(task_id)
        if os.path.exists(path):
            os.remove(path)
            return True
        return False
