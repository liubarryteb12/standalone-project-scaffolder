"""
切面钩子：审计与留痕自动化钩子
"""
import logging
from typing import Dict, Any
from core.hooks import BaseHook
from storage.audit_logger import AuditLogger

logger = logging.getLogger(__name__)

class AuditHook(BaseHook):
    def __init__(self):
        self.audit_logger = AuditLogger()

    def on_task_start(self, task_id: str, context: Dict[str, Any]) -> None:
        logger.info(f"[AuditHook] 任务启动追踪: ID={task_id}, Event={context.get('event_type')}")

    def pre_tool_call(self, task_id: str, tool_name: str, args: Dict[str, Any]) -> bool:
        # 审计钩子只做记录，不阻断
        return True

    def post_tool_call(self, task_id: str, tool_name: str, args: Dict[str, Any], result: Dict[str, Any]) -> None:
        # 工具执行完毕后，自动记录全量审计日志
        self.audit_logger.record_entry(
            task_id=task_id,
            event_type="hook_automated_audit",
            skill_name="hook_monitored",
            agent_reasoning="Triggered automatically by AuditHook",
            tool_call={"tool_name": tool_name, "arguments": args},
            execution_result=result
        )

    def on_failure(self, task_id: str, error: Exception, context: Dict[str, Any]) -> None:
        logger.error(f"[AuditHook] 任务失败告警记录: ID={task_id}, Error={error}")
