"""
单测：运行时高级可靠性组件测试 (Hooks, Checkpoint, TaskList, Loop, Info)
"""
import os
import sys
import pytest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from core.hooks import HookManager
from hooks.safety_hook import SafetyHook
from core.checkpoint import CheckpointManager
from core.tasklist import TaskList, SubTaskStatus
from core.loop_controller import LoopController, LoopExceededMaxIterationsError
from core.environment_info import EnvironmentInfo

def test_environment_info_collection():
    """测试环境信息收集器"""
    data = EnvironmentInfo.collect()
    assert "os_name" in data
    assert "python_version" in data
    assert "working_directory" in data
    md = EnvironmentInfo.to_markdown()
    assert "- **OS**:" in md

def test_safety_hook_blocks_forbidden_keyword():
    """测试安全钩子能够前置拦截违禁关键词"""
    manager = HookManager()
    manager.register_hook(SafetyHook())
    
    # 正常调用应放行
    allowed = manager.trigger_pre_tool_call(
        task_id="t-001",
        tool_name="test_tool",
        args={"action": "restart_node"}
    )
    assert allowed is True
    
    # 违禁指令必须被阻断
    blocked = manager.trigger_pre_tool_call(
        task_id="t-002",
        tool_name="dangerous_tool",
        args={"command": "rm -rf /var/data"}
    )
    assert blocked is False

def test_tasklist_dependency_resolution():
    """测试任务清单的前置依赖推进逻辑"""
    tl = TaskList(plan_id="plan-001")
    t1 = tl.add_task(step_id="step-1", name="初始化环境")
    t2 = tl.add_task(step_id="step-2", name="执行数据库迁移", dependencies=["step-1"])
    
    # 刚开始只有 step-1 可执行，step-2 依赖 step-1
    next_task = tl.get_next_runnable_task()
    assert next_task.step_id == "step-1"
    
    # 完成 step-1 后，step-2 变为可执行
    tl.mark_task_status("step-1", SubTaskStatus.COMPLETED, output={"status": "ok"})
    next_task_2 = tl.get_next_runnable_task()
    assert next_task_2.step_id == "step-2"
    
    tl.mark_task_status("step-2", SubTaskStatus.COMPLETED)
    assert tl.is_all_completed() is True

def test_checkpoint_save_and_resume(tmp_path):
    """测试断点检查点的保存与加载"""
    ckpt_mgr = CheckpointManager(checkpoint_dir=str(tmp_path))
    ckpt_mgr.save_checkpoint(
        task_id="task-resume-test",
        current_step="step-2",
        task_status="RUNNING",
        context_data={"key": "val123"},
        completed_steps=["step-1"]
    )
    
    loaded = ckpt_mgr.load_checkpoint("task-resume-test")
    assert loaded is not None
    assert loaded["current_step"] == "step-2"
    assert loaded["completed_steps"] == ["step-1"]
    assert loaded["context_data"]["key"] == "val123"

def test_loop_controller_max_iterations():
    """测试循环控制器超过最大次数时触发硬性熔断"""
    loop = LoopController(loop_name="test-loop", max_iterations=3)
    loop.start()
    
    assert loop.next_iteration() == 1
    assert loop.next_iteration() == 2
    assert loop.next_iteration() == 3
    
    # 第 4 次必须抛出 LoopExceededMaxIterationsError 熔断
    with pytest.raises(LoopExceededMaxIterationsError):
        loop.next_iteration()
