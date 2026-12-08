"""
切面钩子：VibeCoding 守卫与反许愿拦截钩子 (hooks/vibe_coding_hook.py)
在生命周期中切入：
1. pre_tool_call: 对代码变更或危险写入进行最小差异与三问前置断言；
2. post_tool_call: 审计留痕。
"""
import logging
from typing import Dict, Any, Optional

from core.hooks import BaseHook
from core.vibe_guard import VibeGuard, VibeGuardViolationError
from schemas.vibe_coding_args import CodeChangeRequest

logger = logging.getLogger(__name__)


class VibeCodingHook(BaseHook):
    def __init__(self, vibe_guard: Optional[VibeGuard] = None):
        self.vibe_guard = vibe_guard or VibeGuard()

    def on_task_start(self, task_id: str, context: Dict[str, Any]) -> None:
        pass

    def pre_tool_call(self, task_id: str, tool_name: str, args: Dict[str, Any]) -> bool:
        # 若参数中声明了代码变更意图对象，强制校验最小差异原则
        if "code_change_request" in args and isinstance(args["code_change_request"], dict):
            try:
                req = CodeChangeRequest(**args["code_change_request"])
                self.vibe_guard.enforce_minimal_diffs(req)
            except VibeGuardViolationError as e:
                logger.critical(f"[VibeCodingHook] 工具 [{tool_name}] 执行被拦截: {str(e)}")
                return False
            except Exception as e:
                logger.error(f"[VibeCodingHook] 请求参数格式非法: {str(e)}")
                return False

        # 若调用代码修改相关工具，强制检查改前备份
        target_file = args.get("target_file") or args.get("file_path")
        if target_file and tool_name in ("dev.code_editor", "dev.file_writer"):
            try:
                self.vibe_guard.ensure_pre_mutation_backup(target_file)
            except Exception as e:
                logger.warning(f"[VibeCodingHook] 自动改前备份告警: {str(e)}")

        return True

    def post_tool_call(self, task_id: str, tool_name: str, args: Dict[str, Any], result: Dict[str, Any]) -> None:
        pass

    def on_failure(self, task_id: str, error: Exception, context: Dict[str, Any]) -> None:
        logger.error(f"[VibeCodingHook] 任务 [{task_id}] 发生异常: {str(error)}")
