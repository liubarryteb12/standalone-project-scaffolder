"""
测试工作区脚手架一键初始化与物理防污染边界守卫
(tests/unit/test_init_workspace_and_boundary.py)
"""
import os
import sys
import shutil
import pytest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from tools.dev.init_workspace import WorkspaceScaffolder
from tools.dev.boundary_guard import BoundaryGuard, BoundaryViolationError


def test_workspace_scaffolder_stamps_out_4_quadrants_and_indexer(tmp_path):
    target_dir = str(tmp_path / "test_scaffold_project")
    scaffolder = WorkspaceScaffolder(target_dir, project_name="Fin_Reconcile_Batch", pipeline_type="general")
    res = scaffolder.scaffold()

    assert res["status"] == "success"
    assert res["created_dirs_count"] > 10

    # 验证第一象限：单线契约与索引骨架
    assert os.path.exists(os.path.join(target_dir, "TODO.md"))
    assert os.path.exists(os.path.join(target_dir, "spec.md"))
    assert os.path.exists(os.path.join(target_dir, "references", "INDEX.yaml"))
    assert os.path.exists(os.path.join(target_dir, "references", "docs", "fin_reconcile_batch_rules.md"))

    with open(os.path.join(target_dir, "TODO.md"), "r", encoding="utf-8") as f:
        content = f.read()
        assert "【项目推进唯一主线清单】Fin_Reconcile_Batch" in content
        assert "怎么算成功" in content
        assert "产物归宿" in content

    # 验证第三象限：物理数据沙箱
    assert os.path.exists(os.path.join(target_dir, "workspace", "01_收件箱_放客户文件", ".gitkeep"))
    assert os.path.exists(os.path.join(target_dir, "workspace", "02_发件箱_给客户成品", ".gitkeep"))
    plan_id = "PLAN_FIN_RECONCILE_BATCH"
    assert os.path.exists(os.path.join(target_dir, "workspace", "runs", plan_id, "00_input"))
    assert os.path.exists(os.path.join(target_dir, "workspace", "runs", plan_id, "01_work"))
    assert os.path.exists(os.path.join(target_dir, "workspace", "runs", plan_id, "02_output"))

    # 验证第四象限：存储与记忆
    assert os.path.exists(os.path.join(target_dir, "storage", "logs", ".gitkeep"))
    assert os.path.exists(os.path.join(target_dir, "storage", "checkpoints", ".gitkeep"))


def test_boundary_guard_blocks_readonly_input_writes():
    # 试图写入 00_input 或客户收件箱必须被拦截
    bad_path1 = "workspace/01_收件箱_放客户文件/modified_sample.csv"
    bad_path2 = "workspace/runs/PLAN_001/00_input/hacked_data.fastq"

    ok1, msg1 = BoundaryGuard.validate_write_path(bad_path1)
    assert ok1 is False
    assert "严禁向只读输入区" in msg1

    ok2, msg2 = BoundaryGuard.validate_write_path(bad_path2)
    assert ok2 is False
    assert "严禁向只读输入区" in msg2

    with pytest.raises(BoundaryViolationError):
        BoundaryGuard.enforce_write(bad_path1)


def test_boundary_guard_blocks_dumping_output_to_root():
    # 试图直接将产物散落在根目录下必须被拦截
    root_png = "volcano_final.png"
    root_csv = "result_deg.csv"
    root_zip = "deliverable.zip"

    ok_png, msg_png = BoundaryGuard.validate_write_path(root_png)
    assert ok_png is False
    assert "严禁将业务产物直接倾倒在工程根目录" in msg_png

    ok_csv, msg_csv = BoundaryGuard.validate_write_path(root_csv)
    assert ok_csv is False

    # 正常写入 02_output 或发件箱必须放行
    good_path1 = "workspace/runs/PLAN_001/02_output/volcano_final.png"
    good_path2 = "workspace/02_发件箱_给客户成品/deliverable.zip"
    good_work = "workspace/runs/PLAN_001/01_work/temp_deg.csv"

    ok_g1, _ = BoundaryGuard.validate_write_path(good_path1)
    assert ok_g1 is True

    ok_g2, _ = BoundaryGuard.validate_write_path(good_path2)
    assert ok_g2 is True

    ok_work, _ = BoundaryGuard.validate_write_path(good_work)
    assert ok_work is True
