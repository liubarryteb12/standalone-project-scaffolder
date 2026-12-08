"""
硬编码与脏路径扫描器 (tools/dev/hardcode_scanner.py)
移植自 stop-wishing (check-hardcode.js) 原则与预检防御思想。
静态扫描 Python, R 与配置文件中的绝对路径残留、预测性魔法数字与明文凭证。
"""
import os
import re
import ast
import logging
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)

# 预设排除目录与文件
DEFAULT_EXCLUDE_DIRS = {
    ".git", "__pycache__", ".pytest_cache", "storage", "workspace", "venv", ".venv", "_backup_framework_20261106"
}
DEFAULT_EXCLUDE_FILES = {
    "hardcode_scanner.py"
}

# 规则匹配正则表达式
RE_ABS_PATH_WIN = re.compile(r"""(?:[a-zA-Z]:[\\/]+(?:Users|Windows|Program|tmp|Temp|data|reference)[^ \r\n"']*)""", re.IGNORECASE)
RE_ABS_PATH_UNIX = re.compile(r"""(?:/(?:home|Users|tmp|var|opt)/[^ \r\n"']+)""", re.IGNORECASE)
RE_CREDENTIALS = re.compile(r"""(?i)(?:password|secret|api[_-]?key|token)\s*[:=]\s*['"][a-zA-Z0-9_\-]{8,}['"]""")
RE_SUSPECT_MAGIC_NUMBERS = re.compile(r"""\b(?:17982|17,982)\b""") # 历史特定排查的写死魔法数字

class HardcodeScanner:
    """静态硬编码与环境残留扫描器"""

    @classmethod
    def scan_file(cls, file_path: str) -> List[Dict[str, Any]]:
        violations = []
        if not os.path.isfile(file_path):
            return violations

        filename = os.path.basename(file_path)
        if filename in DEFAULT_EXCLUDE_FILES:
            return violations

        ext = os.path.splitext(file_path)[1].lower()
        if ext not in (".py", ".r", ".yaml", ".yml", ".json", ".sh", ".bat"):
            return violations

        try:
            with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                content = f.read()
                lines = content.splitlines()
        except Exception as e:
            logger.warning(f"无法读取文件 {file_path}: {e}")
            return violations

        # 1. 逐行正则检查
        for line_no, line in enumerate(lines, start=1):
            stripped = line.strip()
            # 跳过纯注释行
            if stripped.startswith(("#", "//", "/*", "*")):
                continue

            # 检查绝对路径残留
            for match in RE_ABS_PATH_WIN.finditer(line):
                violations.append({
                    "file": file_path,
                    "line": line_no,
                    "rule": "RULE_ABSOLUTE_PATH_WIN",
                    "severity": "HIGH",
                    "matched": match.group(0),
                    "message": "检测到本地写死 Windows 绝对路径，违反三态工作区路径注入契约"
                })

            for match in RE_ABS_PATH_UNIX.finditer(line):
                violations.append({
                    "file": file_path,
                    "line": line_no,
                    "rule": "RULE_ABSOLUTE_PATH_UNIX",
                    "severity": "HIGH",
                    "matched": match.group(0),
                    "message": "检测到本地写死 Unix 绝对路径，违反三态工作区路径注入契约"
                })

            # 检查预测性魔法数字
            for match in RE_SUSPECT_MAGIC_NUMBERS.finditer(line):
                violations.append({
                    "file": file_path,
                    "line": line_no,
                    "rule": "RULE_PREDICTIVE_MAGIC_NUMBER",
                    "severity": "MEDIUM",
                    "matched": match.group(0),
                    "message": "检测到预测性写死魔法数字 (如 17982)，违背统计判别动态输出原则"
                })

            # 检查明文凭证
            for match in RE_CREDENTIALS.finditer(line):
                violations.append({
                    "file": file_path,
                    "line": line_no,
                    "rule": "RULE_PLAINTEXT_SECRET",
                    "severity": "CRITICAL",
                    "matched": match.group(0),
                    "message": "检测到疑似明文凭证/密钥，存在泄密风险"
                })

        # 2. 如果是 Python 文件，做一层 AST 深度检查
        if ext == ".py":
            try:
                tree = ast.parse(content, filename=file_path)
                for node in ast.walk(tree):
                    if isinstance(node, ast.Constant) and isinstance(node.value, str):
                        val = node.value
                        if (re.match(r"^[A-Za-z]:[\/]", val) or "/home/" in val) and not val.endswith((".py", ".md")):
                            # 避免重复记录相同行的警告
                            if not any(v["line"] == getattr(node, "lineno", 0) for v in violations):
                                violations.append({
                                    "file": file_path,
                                    "line": getattr(node, "lineno", 0),
                                    "rule": "RULE_AST_HARDCODED_STRING",
                                    "severity": "HIGH",
                                    "matched": val[:40] + ("..." if len(val) > 40 else ""),
                                    "message": "AST 扫描发现 Python 字符串常量包含硬编码系统绝对路径"
                                })
            except Exception:
                pass

        return violations

    @classmethod
    def scan_directory(cls, target_dir: str, exclude_dirs: Optional[List[str]] = None) -> Dict[str, Any]:
        """全量目录扫描"""
        excludes = set(exclude_dirs or []).union(DEFAULT_EXCLUDE_DIRS)
        all_violations = []
        files_scanned = 0

        for root, dirs, files in os.walk(target_dir):
            dirs[:] = [d for d in dirs if d not in excludes]
            for file in files:
                file_path = os.path.join(root, file)
                v = cls.scan_file(file_path)
                if v:
                    all_violations.extend(v)
                files_scanned += 1

        return {
            "target_dir": target_dir,
            "files_scanned": files_scanned,
            "violations_count": len(all_violations),
            "is_clean": len(all_violations) == 0,
            "violations": all_violations
        }

def scan_codebase(target_dir: str = ".", exclude_dirs: Optional[List[str]] = None) -> Dict[str, Any]:
    """供白名单工具网关调用的确定性实现"""
    return HardcodeScanner.scan_directory(target_dir=target_dir, exclude_dirs=exclude_dirs)
