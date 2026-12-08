"""
自动化六维代码审查器 (tools/dev/auto_reviewer.py)
基于 stop_wishing_review 规约实现确定性代码审查：
1. 正确性：AST 语法解析合法性；
2. 安全性：调用 HardcodeScanner 扫描绝对路径、凭据泄漏与环境残留；
3. 最小差异：单步改动行数超标研判；
4. 综合研判：给出 PASS / WARN / BLOCKED 结论。
"""
import os
import sys
import ast
import logging
from enum import Enum
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from tools.dev.hardcode_scanner import HardcodeScanner

logger = logging.getLogger(__name__)


class ReviewVerdict(str, Enum):
    PASS = "PASS"
    WARN = "WARN"
    BLOCKED = "BLOCKED"


@dataclass
class ReviewReport:
    file_path: str
    verdict: ReviewVerdict = ReviewVerdict.PASS
    syntax_valid: bool = True
    hardcode_violations: int = 0
    diff_lines: int = 0
    issues: List[str] = field(default_factory=list)


class AutoReviewer:
    def __init__(self, project_root: Optional[str] = None, max_diff_lines: int = 200):
        self.project_root = project_root or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.max_diff_lines = max_diff_lines

    def review_file(self, file_path: str, diff_lines: int = 0) -> ReviewReport:
        """对单个文件执行工程审查"""
        report = ReviewReport(file_path=file_path, diff_lines=diff_lines)

        if not os.path.exists(file_path):
            report.verdict = ReviewVerdict.BLOCKED
            report.issues.append(f"待审查文件不存在: {file_path}")
            return report

        # 1. 语法正确性检查 (对 Python 文件执行 AST 编译)
        if file_path.endswith(".py"):
            try:
                with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
                    source = f.read()
                ast.parse(source, filename=file_path)
                report.syntax_valid = True
            except SyntaxError as e:
                report.syntax_valid = False
                report.issues.append(f"SyntaxError 语法错误: 行 {e.lineno}: {e.msg}")
            except Exception as e:
                report.syntax_valid = False
                report.issues.append(f"代码解析异常: {str(e)}")

        # 2. 安全与硬编码扫描
        violations = HardcodeScanner.scan_file(file_path)
        report.hardcode_violations = len(violations)
        for v in violations:
            report.issues.append(f"安全红线告警 [{v.get('type')}]: 第 {v.get('line_num')} 行包含硬编码或绝对路径")

        # 3. 最小差异行数合规判断
        if diff_lines > self.max_diff_lines:
            report.issues.append(f"改动行数 ({diff_lines} 行) 超出最小差异推荐阈值 ({self.max_diff_lines} 行)")

        # 4. 判定最终裁决 (Verdict)
        if not report.syntax_valid or report.hardcode_violations > 0:
            report.verdict = ReviewVerdict.BLOCKED
        elif diff_lines > self.max_diff_lines:
            report.verdict = ReviewVerdict.WARN
        else:
            report.verdict = ReviewVerdict.PASS

        return report
