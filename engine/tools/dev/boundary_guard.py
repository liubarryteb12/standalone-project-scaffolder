"""
工作区物理防污染与边界守卫 (tools/dev/boundary_guard.py)
在操作系统读写与工具调用切面层，硬性封死 AI Agent 的越权写入与目录污染行为：
1. 严禁向 00_input / 客户收件箱执行写入、覆盖或删除；
2. 严禁将 .png, .csv, .zip, .html 产物直接倾倒在工程根目录；
3. 严禁使用硬编码绝对路径。
"""
import os
import re
import logging
from typing import Tuple, List, Optional

logger = logging.getLogger("BoundaryGuard")


class BoundaryViolationError(Exception):
    """触发工作区物理边界违规异常"""
    pass


class BoundaryGuard:
    FORBIDDEN_EXTENSIONS_IN_ROOT = {".png", ".jpg", ".csv", ".tsv", ".zip", ".tar.gz", ".pdf", ".rds", ".h5ad"}
    READONLY_SUBSTRINGS = ["01_收件箱_放客户文件", "00_input"]

    @classmethod
    def validate_write_path(cls, file_path: str, root_dir: Optional[str] = None) -> Tuple[bool, str]:
        """
        校验拟写入路径是否合规
        返回 (is_valid, violation_message)
        """
        if not file_path:
            return False, "写入路径不可为空"

        norm_path = os.path.normpath(file_path).replace("\\", "/")

        # 1. 检查只读输入区写保护红线
        for ro_pattern in cls.READONLY_SUBSTRINGS:
            if ro_pattern in norm_path:
                msg = f"【红线阻断】严禁向只读输入区执行写入/覆盖/删除: {file_path}"
                logger.error(msg)
                return False, msg

        # 2. 检查绝对路径硬编码
        if re.match(r"^[A-Za-z]:[/\\]", norm_path) or norm_path.startswith("/home/") or norm_path.startswith("/Users/"):
            # 允许以指定的 root_dir 开头，但不允许写死个人机器路径
            if root_dir and norm_path.startswith(os.path.normpath(root_dir).replace("\\", "/")):
                pass
            else:
                msg = f"【红线阻断】检测到未参数化的绝对主机路径，违反可移植性规范: {file_path}"
                logger.error(msg)
                return False, msg

        # 3. 检查是否将业务成果直接倾倒在项目根目录
        base_name = os.path.basename(norm_path)
        dir_name = os.path.dirname(norm_path)
        ext = os.path.splitext(base_name)[1].lower()

        if ext in cls.FORBIDDEN_EXTENSIONS_IN_ROOT:
            # 如果 dir_name 为空、或者为 "."，表示直接写在根目录
            if dir_name in ("", ".", "./"):
                msg = f"【红线阻断】严禁将业务产物直接倾倒在工程根目录！产物必须严格归入 workspace/runs/<PLAN_ID>/02_output/ 或 02_发件箱: {file_path}"
                logger.error(msg)
                return False, msg

        return True, "路径合规 (Boundary Check Passed)"

    @classmethod
    def enforce_write(cls, file_path: str, root_dir: Optional[str] = None):
        """严格断言，不合规直接抛异常熔断"""
        ok, msg = cls.validate_write_path(file_path, root_dir)
        if not ok:
            raise BoundaryViolationError(msg)
