"""
单测：VibeCoding 质量守卫与运行时防反许愿拦截器 (tests/unit/test_vibe_guard.py)
验证：
1. 三问澄清守卫 (ClarificationGuard)：无三问记录强阻断，有三问合法放行
2. 最小差异守卫 (MinimalDiffsGuard)：单次改动行数超标拦截
3. 变更前备份守卫 (BackupGuard)：无快照时自动触发创建
4. Pydantic 强类型模式校验 (ClarificationRecord, CodeChangeRequest)
5. 变异反证：删除三问必要字段导致校验失败
"""
import os
import sys
import pytest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from core.vibe_guard import VibeGuard, VibeGuardViolationError
from schemas.vibe_coding_args import ClarificationRecord, CodeChangeRequest


def test_clarification_record_schema_validation():
    """测试三问澄清记录的 Pydantic 强类型校验"""
    # 正常三问记录
    valid_data = {
        "task_id": "step-01",
        "input_assumptions": "输入为合法的 CSV 业务数据表，不包含空行",
        "boundary_impact": "仅影响 tools/dev/ 目录，不修改 references_db 只读区",
        "acceptance_command": "python -m pytest tests/unit/test_dispatcher.py"
    }
    record = ClarificationRecord(**valid_data)
    assert record.task_id == "step-01"
    assert "CSV" in record.input_assumptions

    # 缺失关键验收指令字段报错
    with pytest.raises(Exception):
        ClarificationRecord(
            task_id="step-02",
            input_assumptions="test",
            boundary_impact="test"
            # 缺失 acceptance_command
        )


def test_vibe_guard_clarification_enforcement(tmp_path):
    """测试三问澄清守卫：无记录阻断，有记录放行"""
    guard = VibeGuard(workspace_dir=str(tmp_path))
    task_id = "task-calc-001"

    # 1. 尚未进行三问澄清，强行推进应被阻断
    with pytest.raises(VibeGuardViolationError) as exc_info:
        guard.enforce_clarification(task_id)
    assert "三问澄清" in str(exc_info.value)

    # 2. 写入三问澄清记录
    record = ClarificationRecord(
        task_id=task_id,
        input_assumptions="输入数据已落入 00_input",
        boundary_impact="仅在 01_work 进行中间态处理",
        acceptance_command="python -c \"import os; assert os.path.exists('01_work')\""
    )
    guard.save_clarification(record)

    # 3. 再次核验应顺利放行
    verified = guard.enforce_clarification(task_id)
    assert verified is True


def test_vibe_guard_minimal_diffs():
    """测试最小差异原则守卫：超出设定阈值时阻断"""
    guard = VibeGuard(max_diff_lines=150, max_affected_files=3)

    # 1. 合规的小改动放行
    normal_request = CodeChangeRequest(
        change_summary="修复空指针异常",
        affected_files=["core/spec_compiler.py"],
        estimated_diff_lines=25
    )
    assert guard.enforce_minimal_diffs(normal_request) is True

    # 2. 超大行数改动阻断 (Vibe Coding 典型反模式：随手重写几百行)
    massive_lines_request = CodeChangeRequest(
        change_summary="随手重构整个模块",
        affected_files=["core/tasklist.py"],
        estimated_diff_lines=350
    )
    with pytest.raises(VibeGuardViolationError) as exc_info:
        guard.enforce_minimal_diffs(massive_lines_request)
    assert "超出最大允许差异行数" in str(exc_info.value)

    # 3. 超多无关文件改动阻断
    massive_files_request = CodeChangeRequest(
        change_summary="随手批量格式化所有文件",
        affected_files=["file1.py", "file2.py", "file3.py", "file4.py", "file5.py"],
        estimated_diff_lines=50
    )
    with pytest.raises(VibeGuardViolationError) as exc_info:
        guard.enforce_minimal_diffs(massive_files_request)
    assert "触碰文件数过多" in str(exc_info.value)


def test_vibe_guard_pre_mutation_backup(tmp_path):
    """测试代码修改前备份守卫：自动创建安全快照"""
    guard = VibeGuard(workspace_dir=str(tmp_path))
    dummy_file = tmp_path / "important_logic.py"
    dummy_file.write_text("def run(): pass", encoding="utf-8")

    backup_path = guard.ensure_pre_mutation_backup(str(dummy_file))
    assert os.path.exists(backup_path)
    assert "important_logic.py" in backup_path


def test_vibe_guard_mutation_counter_evidence(tmp_path):
    """
    变异反证：构造虚假、空口承诺的三问记录（如 acceptance_command 为空或 pass），
    必须被守卫判定为无效澄清，证明防线未放水。
    """
    guard = VibeGuard(workspace_dir=str(tmp_path))
    task_id = "task-fake-001"

    # 空洞敷衍的三问
    with pytest.raises(Exception):
        ClarificationRecord(
            task_id=task_id,
            input_assumptions="",  # 空输入
            boundary_impact="随便改改",
            acceptance_command="pass"  # 无效断言
        )
