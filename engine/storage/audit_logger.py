"""
审计日志记录器 (Audit Logger)
将每一次事件触发、Agent 推理决策、工具参数校验及最终执行结果持久化至本地 JSON Lines 审计文件。
"""
import os
import json
import time
from typing import Dict, Any

class AuditLogger:
    def __init__(self, log_dir: str = None):
        if log_dir is None:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            log_dir = os.path.join(base_dir, "storage", "logs")
        os.makedirs(log_dir, exist_ok=True)
        self.log_file = os.path.join(log_dir, "audit_trail.jsonl")

    def record_entry(
        self,
        task_id: str,
        event_type: str,
        skill_name: str,
        agent_reasoning: str,
        tool_call: Dict[str, Any],
        execution_result: Dict[str, Any]
    ) -> None:
        entry = {
            "timestamp": int(time.time() * 1000),
            "task_id": task_id,
            "event_type": event_type,
            "skill_name": skill_name,
            "agent_reasoning": agent_reasoning,
            "tool_call": tool_call,
            "execution_result": execution_result
        }
        with open(self.log_file, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry, ensure_ascii=False) + "\n")
