"""
单测：治理文档机器化编译器 (tests/unit/test_governance_compiler.py)
验证：
1. SPEC.md 三大原则结构化提取
2. SCOPE.md REJ 否决台账结构化校验及 enforced_by 物理文件存在性
3. AGENT.md 负向红线与 SafetyHook 对应性
4. 变异反证：破坏 enforced_by 路径必须触发校验失败
"""
import os
import sys
import pytest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from core.governance_compiler import GovernanceCompiler, GovernanceValidationError


def test_governance_compiler_spec_extraction():
    """测试 SPEC.md 核心三原则与负向红线被正确提取"""
    compiler = GovernanceCompiler(project_root=PROJECT_ROOT)
    spec_data = compiler.compile_spec()
    
    assert "code_sandwich" in spec_data["principles"]
    assert "least_context" in spec_data["principles"]
    assert "negative_constraints" in spec_data["principles"]
    assert len(spec_data["negative_redlines"]) >= 3


def test_governance_compiler_scope_rej_validation():
    """测试 SCOPE.md REJ 否决台账的 5 字段与物理文件存在性"""
    compiler = GovernanceCompiler(project_root=PROJECT_ROOT)
    scope_data = compiler.compile_scope()
    
    rej_items = scope_data["rej_items"]
    assert len(rej_items) >= 4
    
    for item in rej_items:
        assert item["id"].startswith("REJ-")
        assert item["status"] in {"生效", "搁置", "已撤销"}
        assert len(item["rationale"]) > 0
        assert len(item["enforced_by"]) > 0
        assert len(item["reviewed_by"]) > 0
        
        # 验证 enforced_by 指向的文件在仓库中物理存在
        enforced_full = os.path.join(PROJECT_ROOT, item["enforced_by"])
        assert os.path.exists(enforced_full), f"REJ 门禁文件不存在: {item['enforced_by']}"
        assert os.path.isfile(enforced_full), f"REJ 门禁文件不能是目录: {item['enforced_by']}"


def test_governance_compiler_agent_rules_cross_check():
    """测试 AGENT.md 负向红线与代码防御钩子 (SafetyHook) 的交叉映射"""
    compiler = GovernanceCompiler(project_root=PROJECT_ROOT)
    agent_data = compiler.compile_agent_guide()
    
    assert len(agent_data["negative_constraints"]) >= 3
    assert len(agent_data["execution_workflow_steps"]) == 7


def test_governance_compiler_full_audit():
    """测试全量治理审计通过"""
    compiler = GovernanceCompiler(project_root=PROJECT_ROOT)
    report = compiler.full_governance_audit()
    assert report["is_valid"] is True, f"治理审计失败: {report.get('errors')}"


def test_governance_compiler_mutation_counter_evidence(tmp_path):
    """
    变异反证：人为篡改 SCOPE.md，使 enforced_by 指向一个不存在的幽灵文件，
    必须触发 GovernanceValidationError，证明门禁咬住目标。
    """
    bad_scope_content = (
        "# 系统范围与边界管理规范 (SCOPE.md)\n"
        "## 1. 核心边界划分\n"
        "### ✅ 本平台坚决承载的范围\n"
        "- 工作流\n"
        "### ❌ 本平台绝对不做的范围\n"
        "- 不做脱缰智能体\n\n"
        "## 2. 已否决设计清单 (Already Decided / Rejected)\n"
        "| 编号 (id) | 状态 (status) | 提议内容与否决理由 (rationale) | 强制执行者 (enforced_by) | 复审依据 (reviewed_by) |\n"
        "|---|---|---|---|---|\n"
        "| REJ-999 | 生效 | 恶意虚假提议 | nonexistent/ghost_gate.py | 架构组 |\n"
    )
    scope_file = tmp_path / "SCOPE.md"
    scope_file.write_text(bad_scope_content, encoding="utf-8")
    
    compiler = GovernanceCompiler(project_root=str(tmp_path))
    with pytest.raises(GovernanceValidationError) as exc_info:
        compiler.compile_scope(scope_file_path=str(scope_file))
    
    assert "ghost_gate.py" in str(exc_info.value)
