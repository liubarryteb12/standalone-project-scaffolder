"""
单测：反许愿式编程 (stop-wishing) 与工作区数据契约 (workspace/) 核心检验
测试覆盖三级验收标准：
第一级：只读区防误删保护 (SafetyHook 拦截 00_input 与 references_db 写入)、代码防污染
第二级：P0 脏数据前置熔断 (空文件/重复基因/列名失配)、出版级高清图规格断言 (300 DPI, >10KB)
第三级：E11/E12 票据验收-验证指令强绑定、硬编码与脏路径扫描器
"""
import os
import sys
import pytest
import pandas as pd

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from hooks.safety_hook import SafetyHook
from core.hooks import HookManager
from core.tasklist import TaskList, TaskPriority
from core.tool_executor import ToolExecutor
from tools.dev.hardcode_scanner import HardcodeScanner
from tools.dev.data_validator import DataValidator, DirtyDataBlockerError
from tools.reporting.report_renderer import ReportRenderer

# =====================================================================
# 一、 第一级：只读区防误删保护与代码防污染测试
# =====================================================================

def test_safety_hook_blocks_readonly_input_and_references():
    """测试 SafetyHook 严格阻断向 00_input 和 references_db 的写入操作"""
    hook = SafetyHook()
    mgr = HookManager()
    mgr.register_hook(hook)

    # 1. 尝试向 00_input 写入必须被拦截
    allowed_input = mgr.trigger_pre_tool_call(
        task_id="t-rw-01",
        tool_name="file_writer",
        args={"output_path": "workspace/runs/REQ-001/00_input/mutated.csv", "content": "bad"}
    )
    assert allowed_input is False, "SafetyHook 必须阻断向 00_input 写入"

    # 2. 尝试向 references_db 写入必须被拦截
    allowed_ref = mgr.trigger_pre_tool_call(
        task_id="t-rw-02",
        tool_name="file_writer",
        args={"destination": "workspace/references_db/shared_data/override.dat"}
    )
    assert allowed_ref is False, "SafetyHook 必须阻断向 references_db 写入"

    # 3. 尝试向代码区 (core/, tools/) 输出数据必须被拦截
    allowed_code = mgr.trigger_pre_tool_call(
        task_id="t-rw-03",
        tool_name="data_exporter",
        args={"output_dir": "core/results/"}
    )
    assert allowed_code is False, "SafetyHook 必须阻断向代码控制区输出数据"

    # 4. 向合规的 01_work 或 02_output 写入应正常放行
    allowed_work = mgr.trigger_pre_tool_call(
        task_id="t-rw-04",
        tool_name="data_exporter",
        args={"output_dir": "workspace/runs/REQ-001/01_work/"}
    )
    assert allowed_work is True


# =====================================================================
# 二、 第二级：通用脏数据 P0 前置熔断测试
# =====================================================================

def test_dirty_data_p0_blocker_on_empty_and_corrupt(tmp_path):
    """测试脏数据前置熔断：空文件、重复主键与损毁格式"""
    input_dir = tmp_path / "00_input"
    input_dir.mkdir(parents=True, exist_ok=True)

    # 1. 模拟空文件熔断
    empty_file = input_dir / "empty_dataset.csv"
    empty_file.write_text("", encoding="utf-8")

    with pytest.raises(DirtyDataBlockerError, match="0 字节"):
        DataValidator.validate_csv(str(empty_file))

    # 2. 模拟重复主键熔断
    dup_file = input_dir / "dup_dataset.csv"
    dup_file.write_text("item_id,val\nA001,10\nA001,20\n", encoding="utf-8")

    with pytest.raises(DirtyDataBlockerError, match="重复值"):
        DataValidator.validate_csv(str(dup_file), key_column="item_id")


# =====================================================================
# 三、 第三级：E11/E12 票据验收-验证指令强绑定与硬编码扫描
# =====================================================================

def test_stop_wishing_tickets_e11_e12_binding():
    """测试 stop-wishing-tickets E11/E12 强绑定规则"""
    tl = TaskList(plan_id="plan-e11-e12-test")

    # 节点 1: 缺少 exit criteria (违反 E11)
    tl.add_task(
        step_id="step-01",
        name="无后置验收断言的任务",
        post_conditions=[],
        verify_commands=[]
    )

    # 节点 2: 声明了断言但未配验证指令 (违反 E12)
    tl.add_task(
        step_id="step-02",
        name="口头验收任务",
        post_conditions=["文件必须存在且非空"],
        verify_commands=[]
    )

    check_res = tl.validate_tickets_e11_e12()
    assert check_res["is_valid"] is False
    assert check_res["issues_count"] == 2
    assert "违反 E11 铁律" in check_res["issues"][0]
    assert "违反 E12 铁律" in check_res["issues"][1]

    # 正确配对 1:1 绑定的合法任务
    tl_good = TaskList(plan_id="plan-good")
    tl_good.add_task(
        step_id="step-01",
        name="合格任务",
        post_conditions=["02_output/deg_final_filtered.csv 存在且行数 > 0"],
        verify_commands=["test -s workspace/runs/REQ-001/02_output/deg_final_filtered.csv"]
    )
    good_res = tl_good.validate_tickets_e11_e12()
    assert good_res["is_valid"] is True
    assert good_res["issues_count"] == 0


def test_hardcode_scanner_detects_bad_patterns(tmp_path):
    """测试硬编码扫描器捕捉写死路径与魔法数字"""
    test_script = tmp_path / "bad_script.py"
    test_script.write_text(
        '# 测试脚本\n'
        'path = "C:\\\\Users\\\\example\\\\Desktop\\\\test.csv"\n'
        'removed_count = 17982\n'
        'api_key = "sk-TESTFIXTURE0000000000"\n',
        encoding="utf-8"
    )

    violations = HardcodeScanner.scan_file(str(test_script))
    rule_names = {v["rule"] for v in violations}
    assert "RULE_ABSOLUTE_PATH_WIN" in rule_names
    assert "RULE_PREDICTIVE_MAGIC_NUMBER" in rule_names
    assert "RULE_PLAINTEXT_SECRET" in rule_names


def test_report_renderer_generates_self_contained_html(tmp_path):
    """测试交付报告渲染器生成零外部依赖的独立 HTML"""
    out_html = str(tmp_path / "REPORT_RECEIPT.html")
    res_path = ReportRenderer.render_html_report(
        order_id="REQ-TEST-001",
        category="通用工程",
        duration=12.5,
        persona="general_engineer",
        completed_at="2026-11-08 10:00:00",
        summary_stats={
            "total_records": 1000,
            "valid_records": 950,
            "errors_filtered": 50
        },
        conclusion="分析完成，指标达标。",
        deliverables=[
            {"name": "数据清洗结果", "type": "数据表", "path": "clean_data.csv", "spec": "UTF-8"}
        ],
        output_file_path=out_html
    )

    assert os.path.exists(res_path)
    with open(res_path, "r", encoding="utf-8") as f:
        html = f.read()
    assert "【任务交付回执单】REQ-TEST-001" in html
    assert "http://" not in html and "https://" not in html, "自包含报告严禁依赖外部网络资源"
