"""
平台生命周期切面钩子系统 (Lifecycle Hook System)
定义标准 Hook 接口，允许在任务开始、工具执行前、工具执行后、任务失败及人工审批前插入切面逻辑。
"""
import logging
from abc import ABC, abstractmethod
from typing import Dict, Any, List

logger = logging.getLogger(__name__)

class BaseHook(ABC):
    @abstractmethod
    def on_task_start(self, task_id: str, context: Dict[str, Any]) -> None:
        """任务启动时触发"""
        pass

    @abstractmethod
    def pre_tool_call(self, task_id: str, tool_name: str, args: Dict[str, Any]) -> bool:
        """
        工具执行前触发，返回 False 将直接阻断工具执行
        """
        pass

    @abstractmethod
    def post_tool_call(self, task_id: str, tool_name: str, args: Dict[str, Any], result: Dict[str, Any]) -> None:
        """工具执行成功后触发"""
        pass

    @abstractmethod
    def on_failure(self, task_id: str, error: Exception, context: Dict[str, Any]) -> None:
        """发生未捕获异常或任务失败时触发"""
        pass

class HookManager:
    def __init__(self):
        self._hooks: List[BaseHook] = []

    def register_hook(self, hook: BaseHook) -> None:
        self._hooks.append(hook)
        logger.info(f"[HookManager] 已装载钩子插件: {hook.__class__.__name__}")

    def trigger_task_start(self, task_id: str, context: Dict[str, Any]) -> None:
        for hook in self._hooks:
            try:
                hook.on_task_start(task_id, context)
            except Exception as e:
                logger.error(f"[Hook:{hook.__class__.__name__}] on_task_start 异常: {e}")

    def trigger_pre_tool_call(self, task_id: str, tool_name: str, args: Dict[str, Any]) -> bool:
        for hook in self._hooks:
            try:
                allowed = hook.pre_tool_call(task_id, tool_name, args)
                if not allowed:
                    logger.warning(f"[Hook:{hook.__class__.__name__}] 拒绝了工具 [{tool_name}] 的执行！")
                    return False
            except Exception as e:
                logger.error(f"[Hook:{hook.__class__.__name__}] pre_tool_call 异常拦截: {e}")
                return False
        return True

    def trigger_post_tool_call(self, task_id: str, tool_name: str, args: Dict[str, Any], result: Dict[str, Any]) -> None:
        for hook in self._hooks:
            try:
                hook.post_tool_call(task_id, tool_name, args, result)
            except Exception as e:
                logger.error(f"[Hook:{hook.__class__.__name__}] post_tool_call 异常: {e}")

    def trigger_failure(self, task_id: str, error: Exception, context: Dict[str, Any]) -> None:
        for hook in self._hooks:
            try:
                hook.on_failure(task_id, error, context)
            except Exception as e:
                logger.error(f"[Hook:{hook.__class__.__name__}] on_failure 异常: {e}")
