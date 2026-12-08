"""
VibeCoding 质量守卫与运行时防反许愿引擎 (core/vibe_guard.py)
职责：
1. 强制执行“三问澄清 (Clarify Before Coding)”；
2. 强制执行“最小差异原则 (Minimal Diffs Principle)”，拦截超大行数与无关文件扩散；
3. 强制执行“改前备份 (Backup Before Mutation)”，在覆写前落盘安全快照。
"""
import os
import json
import time
import shutil
import logging
from typing import Dict, Any, Optional

from schemas.vibe_coding_args import ClarificationRecord, CodeChangeRequest

logger = logging.getLogger(__name__)


class VibeGuardViolationError(Exception):
    """VibeCoding 质量违约异常"""
    pass


class VibeGuard:
    def __init__(
        self,
        workspace_dir: Optional[str] = None,
        max_diff_lines: int = 200,
        max_affected_files: int = 4
    ):
        self.workspace_dir = workspace_dir or os.path.abspath("workspace")
        self.max_diff_lines = max_diff_lines
        self.max_affected_files = max_affected_files
        self.backup_dir = os.path.join(self.workspace_dir, ".vibe_backups")
        os.makedirs(self.workspace_dir, exist_ok=True)
        os.makedirs(self.backup_dir, exist_ok=True)

    def _get_clarification_path(self, task_id: str) -> str:
        safe_id = task_id.replace("/", "_").replace("\\", "_")
        return os.path.join(self.workspace_dir, f".clarification_{safe_id}.json")

    def save_clarification(self, record: ClarificationRecord) -> str:
        """保存三问澄清记录"""
        path = self._get_clarification_path(record.task_id)
        with open(path, "w", encoding="utf-8") as f:
            f.write(record.model_dump_json(indent=2))
        logger.info(f"[VibeGuard] 已持久化任务 [{record.task_id}] 三问澄清记录: {path}")
        return path

    def enforce_clarification(self, task_id: str) -> bool:
        """
        强制核验三问澄清记录：
        若未完成三问澄清，直接阻断代码编写或工具执行！
        """
        path = self._get_clarification_path(task_id)
        if not os.path.exists(path):
            err = (
                f"[VibeGuard] 触发反许愿硬拦截！任务 [{task_id}] 尚未完成编码前三问澄清 (Clarify Before Coding)！\n"
                f"在编写代码前，必须明确：1.输入与假设 2.影响与边界 3.可量化机器验收指令。"
            )
            logger.critical(err)
            raise VibeGuardViolationError(err)

        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            record = ClarificationRecord(**data)
            logger.info(f"[VibeGuard] 任务 [{task_id}] 三问澄清合规核验通过！")
            return True
        except Exception as e:
            err = f"[VibeGuard] 任务 [{task_id}] 的三问澄清记录不合法: {str(e)}"
            logger.critical(err)
            raise VibeGuardViolationError(err)

    def enforce_minimal_diffs(self, request: CodeChangeRequest) -> bool:
        """
        强制执行最小差异原则：
        防范凭感觉重构导致的超大差异与触碰无关文件。
        """
        # 1. 检查改动行数上限
        if request.estimated_diff_lines > self.max_diff_lines:
            err = (
                f"[VibeGuard] 违反最小差异原则！预估改动行数 ({request.estimated_diff_lines} 行) "
                f"超出最大允许差异行数 ({self.max_diff_lines} 行)！\n"
                f"请将任务拆解为更小的原子步骤，严禁一次性大面积重写无关代码。"
            )
            logger.warning(err)
            raise VibeGuardViolationError(err)

        # 2. 检查触碰文件数上限
        if len(request.affected_files) > self.max_affected_files:
            err = (
                f"[VibeGuard] 违反最小差异原则！触碰文件数过多 ({len(request.affected_files)} 个 > {self.max_affected_files} 个)！\n"
                f"涉及文件: {request.affected_files}。请收敛修改范围。"
            )
            logger.warning(err)
            raise VibeGuardViolationError(err)

        logger.info(f"[VibeGuard] 变更意图 [{request.change_summary}] 符合最小差异原则。")
        return True

    def ensure_pre_mutation_backup(self, file_path: str) -> str:
        """
        变更前强制备份单个核心文件：
        在原地修改之前创建带时间戳的安全快照。
        """
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"目标文件不存在，无法备份: {file_path}")

        base_name = os.path.basename(file_path)
        timestamp = int(time.time())
        backup_filename = f"{base_name}.{timestamp}.bak"
        backup_path = os.path.join(self.backup_dir, backup_filename)

        shutil.copy2(file_path, backup_path)
        logger.info(f"[VibeGuard] 已为文件 [{file_path}] 创建改前安全快照: {backup_path}")
        return backup_path
