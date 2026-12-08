"""
单测：需求规格书编译与 /goal 自主长程目标执行引擎测试 (core/spec_compiler.py & core/goal_orchestrator.py)
验证：
1. spec.md 自动解析为“阶段/子任务”结构
2. 自动生成带实时进度条的 TODO.md 清单
3. E11/E12 验收与验证指令 1:1 强绑定
4. GoalOrchestrator 自动推进、动态更新 TODO.md、断点断续与过夜完成
"""
import os
import sys
import pytest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from core.spec_compiler import SpecCompiler
from core.goal_orchestrator import GoalOrchestrator
from core.tasklist import TaskPriority, SubTaskStatus

MOCK_SPEC_CONTENT = """# 项目目标：自动化测试系统构建
> 目标描述：快速完成端到端流水线并生成测试报告

## 阶段一：环境检查与初始化
### 任务 1.1: 基础环境依赖自检
- **优先级**: P0_BLOCKER
- **前置依赖**: 无
- **验收标准**: requirements 存在
- **验证指令**: python -c "assert 1 + 1 == 2"

### 任务 1.2: 基础数据加载
- **优先级**: P1_MAJOR
- **前置依赖**: 任务 1.1
- **验收标准**: 数据格式校验通过
- **验证指令**: python -c "print('data check passed')"

## 阶段二：算法处理与产物交付
### 任务 2.1: 运行核心计算
- **优先级**: P1_MAJOR
- **前置依赖**: 任务 1.2
- **验收标准**: 产物输出目录不为空
- **验证指令**: python -c "pass"
"""

def test_spec_compiler_parsing():
    """测试 Markdown 规格书解析为结构化阶段与任务"""
    metadata, tasks = SpecCompiler.parse_spec_content(MOCK_SPEC_CONTENT)

    assert metadata["title"] == "自动化测试系统构建"
    assert "端到端流水线" in metadata["goal_description"]
    assert len(tasks) == 3

    t1 = tasks[0]
    assert t1.step_id == "step-01"
    assert "基础环境依赖自检" in t1.name
    assert t1.priority == TaskPriority.P0_BLOCKER
    assert len(t1.verify_commands) == 1
    assert "assert 1 + 1 == 2" in t1.verify_commands[0]

    t2 = tasks[1]
    assert t2.step_id == "step-02"
    assert t2.dependencies == ["step-01"]  # 自动将“任务 1.1”映射为 step-01

    t3 = tasks[2]
    assert t3.step_id == "step-03"
    assert t3.dependencies == ["step-02"]


def test_compile_to_tasklist_and_todo_markdown(tmp_path):
    """测试编译为 TaskList 并生成 TODO.md"""
    task_list, meta = SpecCompiler.compile_to_tasklist(MOCK_SPEC_CONTENT, plan_id="plan-test-todo")
    assert len(task_list.tasks) == 3

    # 生成初始 TODO
    todo_md = SpecCompiler.render_todo_markdown(task_list, meta)
    assert "# 📋 【阶段任务执行总清单】(TODO.md)" in todo_md
    assert "阶段一：环境检查与初始化" in todo_md
    assert "阶段二：算法处理与产物交付" in todo_md
    assert "[ ] **step-01**" in todo_md
    assert "整体进度: [░░░░░░░░░░░░░░░░░░░░] 0%" in todo_md

    # 模拟完成 step-01
    task_list.mark_task_success("step-01", output={"status": "ok"})
    updated_todo = SpecCompiler.render_todo_markdown(task_list, meta)
    assert "[x] **step-01**" in updated_todo
    assert "33%" in updated_todo

    # 测试落盘同步
    todo_file = tmp_path / "TODO.md"
    SpecCompiler.sync_to_file(str(todo_file), task_list, meta)
    assert os.path.exists(todo_file)
    content = todo_file.read_text(encoding="utf-8")
    assert "[x] **step-01**" in content


def test_goal_orchestrator_autonomous_run(tmp_path):
    """测试 GoalOrchestrator 自主跑完所有任务并更新 TODO.md"""
    spec_file = tmp_path / "spec.md"
    spec_file.write_text(MOCK_SPEC_CONTENT, encoding="utf-8")

    todo_file = tmp_path / "TODO.md"
    sandbox_dir = str(tmp_path / "sandbox")

    orchestrator = GoalOrchestrator(
        spec_path=str(spec_file),
        todo_path=str(todo_file),
        plan_id="goal-unit-test",
        workspace_run_dir=sandbox_dir,
        timeout_seconds=30
    )

    result = orchestrator.run()
    assert result["status"] == "success"

    # 验证 TODO.md 已 100% 打勾完成
    todo_content = todo_file.read_text(encoding="utf-8")
    assert "100%" in todo_content
    assert "[x] **step-01**" in todo_content
    assert "[x] **step-02**" in todo_content
    assert "[x] **step-03**" in todo_content
    assert "🟢 全部圆满完成" in todo_content

    # 验证结题报告已生成
    assert os.path.exists(result["report"])


def test_goal_orchestrator_p0_fail_fast(tmp_path):
    """测试 P0 任务指令验证失败触发 Fail-Fast 熔断保护"""
    bad_spec = """# 目标：失败容灾测试
## 阶段一：严苛准入门禁
### 任务 1.1: 不可能通过的物理检查
- **优先级**: P0_BLOCKER
- **验收标准**: 必须满足绝对真理
- **验证指令**: python -c "assert 1 == 2"
"""
    spec_file = tmp_path / "bad_spec.md"
    spec_file.write_text(bad_spec, encoding="utf-8")
    todo_file = tmp_path / "TODO.md"

    orchestrator = GoalOrchestrator(
        spec_path=str(spec_file),
        todo_path=str(todo_file),
        plan_id="goal-fail-test",
        workspace_run_dir=str(tmp_path / "sandbox_bad")
    )

    result = orchestrator.run()
    assert result["status"] == "halted"

    todo_content = todo_file.read_text(encoding="utf-8")
    assert "[!] **step-01**" in todo_content
    assert "失败原因" in todo_content


def test_compile_rejects_task_without_verify_commands():
    """缺失验证指令的任务必须在编译期报错，禁止用 python -c "pass" 假通过"""
    bad_spec = """# 目标：缺失验证指令反证
## 阶段一：反证阶段
### 任务 1.1: 只有口头验收的任务
- **验收标准**: 必须完成
"""
    with pytest.raises(ValueError) as excinfo:
        SpecCompiler.compile_to_tasklist(bad_spec, plan_id="plan-missing-verify")
    message = str(excinfo.value)
    assert "只有口头验收的任务" in message
    assert "缺失验证指令" in message


def test_compile_allows_empty_verify_only_for_no_artifact_task():
    """唯一例外：无验收断言且描述声明无产物时允许空验证指令"""
    no_artifact_spec = """# 目标：纯说明型任务
## 阶段一：说明阶段
### 任务 1.1: 仅登记状态说明
本任务无产物，仅记录状态说明。
"""
    task_list, _meta = SpecCompiler.compile_to_tasklist(no_artifact_spec, plan_id="plan-no-artifact")
    task = task_list.tasks[0]
    assert task.verify_commands == []
    assert task.post_conditions == []


def test_default_task_uses_real_directory_check_command():
    """空 spec 兜底任务不得再生成无意义的 python -c "pass" 验证指令"""
    _metadata, tasks = SpecCompiler.parse_spec_content("")
    assert len(tasks) == 1
    cmds = tasks[0].verify_commands
    assert len(cmds) == 1
    assert "os.path.isdir" in cmds[0]
    assert 'python -c "pass"' not in cmds[0]
