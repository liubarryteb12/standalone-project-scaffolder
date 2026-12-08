"""
治理文档编译器与运行时宪法守卫 (core/governance_compiler.py)
职责：
1. 解析 SPEC.md 提取三大原则与硬性负向红线；
2. 解析 SCOPE.md 提取并强校验 REJ 否决台账（校验 5 字段完整性与 enforced_by 物理门禁存在性）；
3. 解析 AGENT.md 提取 7 步寻路法与负向约束；
4. 提供全量治理审计 (full_governance_audit)。
"""
import os
import re
import logging
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)


class GovernanceValidationError(Exception):
    """治理规范校验失败异常"""
    pass


class GovernanceCompiler:
    def __init__(self, project_root: Optional[str] = None):
        self.project_root = project_root or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.spec_file = os.path.join(self.project_root, "governance", "CONSTITUTION.md")
        self.scope_file = os.path.join(self.project_root, "SCOPE.md")
        self.agent_file = os.path.join(self.project_root, "AGENT.md")

    def compile_spec(self, spec_file_path: Optional[str] = None) -> Dict[str, Any]:
        """解析架构宪法（优先 governance/CONSTITUTION.md，回退 SPEC.md）"""
        file_path = spec_file_path or self.spec_file
        if not spec_file_path and not os.path.exists(file_path):
            fallback = os.path.join(self.project_root, "SPEC.md")
            if os.path.exists(fallback):
                file_path = fallback
        if not os.path.exists(file_path):
            raise GovernanceValidationError(f"未找到最高宪法文件: {file_path}")

        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()

        principles = []
        if "三明治架构" in content or "Code Sandwich" in content:
            principles.append("code_sandwich")
        if "最小上下文" in content or "Least Context" in content:
            principles.append("least_context")
        if "绝对红线" in content or "Negative Constraints" in content:
            principles.append("negative_constraints")

        # 提取绝对红线条目
        negative_redlines = []
        redlines_section = re.search(r"### 原则三：不可逾越的绝对红线.*?(?:\n## |\Z)", content, re.DOTALL)
        if redlines_section:
            for line in redlines_section.group(0).splitlines():
                line_str = line.strip()
                if re.match(r"^\d+\.\s+", line_str) or line_str.startswith("- "):
                    negative_redlines.append(line_str)

        return {
            "file": file_path,
            "principles": principles,
            "negative_redlines": negative_redlines
        }

    def compile_scope(self, scope_file_path: Optional[str] = None) -> Dict[str, Any]:
        """解析 SCOPE.md 业务边界与 REJ 否决台账"""
        file_path = scope_file_path or self.scope_file
        if not os.path.exists(file_path):
            raise GovernanceValidationError(f"未找到系统边界说明书: {file_path}")

        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()

        # 解析表格中的 REJ 条目
        rej_items: List[Dict[str, Any]] = []
        lines = content.splitlines()
        in_rej_table = False
        headers: List[str] = []

        for line in lines:
            line_str = line.strip()
            if "已否决设计清单" in line_str or "Already Decided" in line_str:
                in_rej_table = True
                continue

            if in_rej_table:
                if line_str.startswith("## ") and "已否决" not in line_str:
                    in_rej_table = False
                    continue

                if line_str.startswith("|") and ("REJ-" in line_str or "编号" in line_str or ":---" in line_str):
                    parts = [p.strip() for p in line_str.split("|")[1:-1]]
                    if not parts:
                        continue
                    if "编号" in parts[0] or "id" in parts[0].lower():
                        headers = parts
                        continue
                    if ":---" in parts[0] or "---" in parts[0]:
                        continue

                    # 解析具体数据行
                    raw_id = re.sub(r"[\*\_]", "", parts[0]).strip()
                    status = parts[1].strip() if len(parts) > 1 else ""
                    rationale = parts[2].strip() if len(parts) > 2 else ""
                    enforced_by = parts[3].strip() if len(parts) > 3 else ""
                    reviewed_by = parts[4].strip() if len(parts) > 4 else ""

                    # 清理 markdown 反引号
                    enforced_by = re.sub(r"[\`]", "", enforced_by).strip()

                    rej_items.append({
                        "id": raw_id,
                        "status": status,
                        "rationale": rationale,
                        "enforced_by": enforced_by,
                        "reviewed_by": reviewed_by
                    })

        # 校验 REJ 条目合法性
        errors = []
        valid_statuses = {"生效", "搁置", "已撤销"}
        for item in rej_items:
            rej_id = item["id"]
            if not re.match(r"^REJ-\d{3}$", rej_id):
                errors.append(f"REJ 条目 ID 格式非法: '{rej_id}', 必须为 REJ-xxx")

            if item["status"] not in valid_statuses:
                errors.append(f"REJ 条目 [{rej_id}] 状态非法: '{item['status']}', 必须在 {valid_statuses} 内")

            if not item["rationale"]:
                errors.append(f"REJ 条目 [{rej_id}] 缺失否决理由 rationale")

            if not item["enforced_by"]:
                errors.append(f"REJ 条目 [{rej_id}] 缺失强制执行者 enforced_by")
            else:
                enf_path = item["enforced_by"]
                if ".." in enf_path:
                    errors.append(f"REJ 条目 [{rej_id}] enforced_by 路径违规逃逸: {enf_path}")
                else:
                    full_enf = os.path.join(self.project_root, enf_path)
                    if not os.path.exists(full_enf):
                        errors.append(f"REJ 条目 [{rej_id}] 绑定的门禁文件物理不存在: {enf_path}")
                    elif os.path.isdir(full_enf):
                        errors.append(f"REJ 条目 [{rej_id}] enforced_by 不能指向目录: {enf_path}")

        if errors:
            raise GovernanceValidationError(f"SCOPE.md REJ 否决台账校验失败 ({len(errors)} 项错误):\n" + "\n".join(errors))

        return {
            "file": file_path,
            "rej_items": rej_items,
            "count": len(rej_items)
        }

    def compile_agent_guide(self, agent_file_path: Optional[str] = None) -> Dict[str, Any]:
        """解析 AGENT.md AI 入职守则"""
        file_path = agent_file_path or self.agent_file
        if not os.path.exists(file_path):
            raise GovernanceValidationError(f"未找到 AI 入职规范文件: {file_path}")

        with open(file_path, "r", encoding="utf-8") as f:
            content = f.read()

        # 提取执行顺序中的 7 步
        workflow_steps = []
        workflow_section = re.search(r"## 2\. 寻路与执行顺序.*?(?:\n## |\Z)", content, re.DOTALL)
        if workflow_section:
            for line in workflow_section.group(0).splitlines():
                m = re.match(r"^\d+\.\s+\*\*(.+?)\*\*", line.strip())
                if m:
                    workflow_steps.append(m.group(1))

        # 提取绝对不可逾越的红线
        negative_constraints = []
        neg_section = re.search(r"## 4\. 绝对不可逾越的红线.*?(?:\n## |\Z)", content, re.DOTALL)
        if neg_section:
            for line in neg_section.group(0).splitlines():
                line_str = line.strip()
                if line_str.startswith("- ❌"):
                    negative_constraints.append(line_str.lstrip("- ❌").strip())

        return {
            "file": file_path,
            "execution_workflow_steps": workflow_steps,
            "negative_constraints": negative_constraints
        }

    def full_governance_audit(self) -> Dict[str, Any]:
        """全量治理审计"""
        errors = []
        spec_data = {}
        scope_data = {}
        agent_data = {}

        try:
            spec_data = self.compile_spec()
        except Exception as e:
            errors.append(f"SPEC.md 编译失败: {str(e)}")

        try:
            scope_data = self.compile_scope()
        except Exception as e:
            errors.append(f"SCOPE.md 编译失败: {str(e)}")

        try:
            agent_data = self.compile_agent_guide()
        except Exception as e:
            errors.append(f"AGENT.md 编译失败: {str(e)}")

        is_valid = len(errors) == 0
        return {
            "is_valid": is_valid,
            "errors": errors,
            "spec": spec_data,
            "scope": scope_data,
            "agent": agent_data
        }
