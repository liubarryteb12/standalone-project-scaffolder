"""
切面钩子：前置安全红线阻断与工作区只读保护钩子
"""
import os
import re
import logging
from typing import Dict, Any
from core.hooks import BaseHook

logger = logging.getLogger(__name__)

class SafetyHook(BaseHook):
    """
    负责在任何工具执行前做最后一层安全核验：
    1. 检测高危违禁指令（如 rm -rf, drop_database）
    2. 拦截对 workspace/references_db/ 与 workspace/runs/<单号>/00_input/ 的写/删操作（只读锁死）
    3. 拦截任何工具试图将客户业务数据输出到代码区（core/, tools/, skills/, schemas/）
    """
    FORBIDDEN_KEYWORDS = ["drop_database", "rm -rf", "delete_all", "format c:"]
    READONLY_MARKERS = ["00_input", "references_db"]
    PROTECTED_CODE_DIRS = ["core", "tools", "skills", "schemas", "governance"]

    def on_task_start(self, task_id: str, context: Dict[str, Any]) -> None:
        pass

    def pre_tool_call(self, task_id: str, tool_name: str, args: Dict[str, Any]) -> bool:
        # 1. 扫描参数中是否包含绝对违禁指令
        args_str = str(args).lower()
        for kw in self.FORBIDDEN_KEYWORDS:
            if kw in args_str:
                logger.critical(f"[SafetyHook] 触发绝对红线阻断！参数中包含违禁词 [{kw}], 操作被强制拦截！")
                return False

        # 2. 检查只读数据区保护 (00_input 与 references_db 严禁写入或删除)
        # 检查参数中声明为输出路径或写入路径的目标
        write_targets = []
        for key in ["output_path", "target_file", "output_dir", "destination", "dest_path", "write_path"]:
            if key in args and isinstance(args[key], str):
                write_targets.append(args[key])

        for path_str in write_targets:
            normalized = path_str.replace("\\", "/").lower()
            for marker in self.READONLY_MARKERS:
                if f"/{marker}" in normalized or normalized.startswith(marker) or f"\\{marker}" in normalized:
                    logger.critical(f"[SafetyHook] 数据安全拦截：严禁向只读数据区 [{marker}] 写入或覆盖数据！目标路径: {path_str}")
                    return False

            # 3. 检查代码区物理隔离：严禁将业务产物输出到代码区
            for code_dir in self.PROTECTED_CODE_DIRS:
                if f"/{code_dir}/" in normalized or normalized.startswith(f"{code_dir}/"):
                    logger.critical(f"[SafetyHook] 控制面防污染拦截：严禁向代码控制区 [{code_dir}] 输出业务数据！目标路径: {path_str}")
                    return False

        return True

    def post_tool_call(self, task_id: str, tool_name: str, args: Dict[str, Any], result: Dict[str, Any]) -> None:
        pass

    def on_failure(self, task_id: str, error: Exception, context: Dict[str, Any]) -> None:
        pass
