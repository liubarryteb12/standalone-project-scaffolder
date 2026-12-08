"""
代码变更影响与治理合规分析器 (tools/dev/diff_analyzer.py)
职责：
1. 解析 unified diff，统计增加行、删除行与受影响文件列表；
2. 识别是否触碰治理受保护文件 (SPEC.md, AGENT.md 等)，自动标定需人工审批 (requires_human_approval)；
3. 识别是否触碰核心防线 (hooks/, schemas/, core/)。
"""
import re
import os
import difflib
import logging
from typing import List, Set, Dict, Any, Optional
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class DiffAnalysisReport:
    total_added: int = 0
    total_removed: int = 0
    affected_files: List[str] = field(default_factory=list)
    touches_governance: bool = False
    touches_critical_core: bool = False
    requires_human_approval: bool = False
    summary: str = ""


class DiffAnalyzer:
    GOVERNANCE_FILES: Set[str] = {
        "SPEC.md", "AGENT.md", "SCOPE.md", "GLOSSARY.md",
        "LICENSES.md", "MIGRATION.md", "SPEC_TEMPLATE.md"
    }

    CRITICAL_PREFIXES: List[str] = [
        "core/", "hooks/", "schemas/", "governance/"
    ]

    def __init__(self, project_root: Optional[str] = None):
        self.project_root = project_root or os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    def analyze_diff_text(self, diff_text: str) -> DiffAnalysisReport:
        """分析统一 diff 文本格式"""
        lines = diff_text.splitlines()
        added_count = 0
        removed_count = 0
        affected_files: List[str] = []

        file_header_re = re.compile(r"^\+\+\+\s+(?:b/)?(.+)")

        for line in lines:
            if line.startswith("+++ "):
                m = file_header_re.match(line)
                if m:
                    file_path = m.group(1).strip()
                    if file_path != "/dev/null" and file_path not in affected_files:
                        affected_files.append(file_path)
            elif line.startswith("+") and not line.startswith("+++"):
                added_count += 1
            elif line.startswith("-") and not line.startswith("---"):
                removed_count += 1

        touches_gov = False
        touches_crit = False
        requires_approval = False

        for fpath in affected_files:
            norm_path = fpath.replace("\\", "/").lstrip("./")
            base_name = os.path.basename(norm_path)

            # 检查是否触碰治理受保护文件
            if base_name in self.GOVERNANCE_FILES or norm_path in self.GOVERNANCE_FILES:
                touches_gov = True
                requires_approval = True

            # 检查是否触碰关键底层防线
            for prefix in self.CRITICAL_PREFIXES:
                if norm_path.startswith(prefix) or f"/{prefix}" in norm_path:
                    touches_crit = True
                    break

        summary = (
            f"变更文件: {len(affected_files)} 个, "
            f"新增: +{added_count} 行, 删除: -{removed_count} 行, "
            f"触碰治理: {'是' if touches_gov else '否'}, "
            f"人工审批需求: {'必须审批' if requires_approval else '自动放行'}"
        )

        return DiffAnalysisReport(
            total_added=added_count,
            total_removed=removed_count,
            affected_files=affected_files,
            touches_governance=touches_gov,
            touches_critical_core=touches_crit,
            requires_human_approval=requires_approval,
            summary=summary
        )

    def analyze_files_diff(self, old_file: str, new_file: str) -> DiffAnalysisReport:
        """对比两个物理文件并产出分析报告"""
        with open(old_file, "r", encoding="utf-8", errors="ignore") as f1:
            lines1 = f1.readlines()
        with open(new_file, "r", encoding="utf-8", errors="ignore") as f2:
            lines2 = f2.readlines()

        diff_gen = difflib.unified_diff(
            lines1, lines2,
            fromfile=f"a/{os.path.basename(old_file)}",
            tofile=f"b/{os.path.basename(new_file)}"
        )
        diff_text = "".join(diff_gen)
        return self.analyze_diff_text(diff_text)
