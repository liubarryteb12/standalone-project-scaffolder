"""
单测：上游 DEGRADED 降级短路契约与进程组连根强杀测试 (4 Argon 第 74 轮 Q2/Q3)
"""
import os
import sys
import pytest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from core.tasklist import TaskList, SubTaskStatus, TaskPriority
from core.loop_controller import LoopController, LoopExceededMaxRetriesError, LoopTimeoutError

def test_degraded_upstream_short_circuits_unaccepted_downstream():
    """测试上游 DEGRADED 且下游未声明 accept_degraded 时，下游立即流转为 BLOCKED_UPSTREAM_DEGRADED 并短路退出"""
    tl = TaskList(plan_id="plan-degrade-short")
    tl.add_task(step_id="step-p1", name="主要计算步骤", priority=TaskPriority.P1_MAJOR)
    tl.add_task(step_id="step-downstream", name="普通下游步骤", dependencies=["step-p1"], accept_degraded=False)
    
    # 上游降级完成
    tl.mark_task_degraded("step-p1", output={"status": "degraded_fallback"})
    
    # 尝试获取下一个可执行任务
    runnable = tl.get_next_runnable_task()
    assert runnable is None, "下游未声明接受降级，绝不能获取到执行权"
    
    downstream_task = tl._find_task("step-downstream")
    assert downstream_task.status == SubTaskStatus.BLOCKED_UPSTREAM_DEGRADED
    assert "BLOCKED_UPSTREAM_DEGRADED" in downstream_task.status.value
    assert "处于降级状态" in downstream_task.error_message

def test_degraded_upstream_allows_explicit_accepted_downstream():
    """测试上游 DEGRADED 且下游显式声明 accept_degraded: True 时，下游可正常执行推进"""
    tl = TaskList(plan_id="plan-degrade-accept")
    tl.add_task(step_id="step-p1", name="主要计算步骤", priority=TaskPriority.P1_MAJOR)
    tl.add_task(step_id="step-downstream", name="具备降级容忍的下游步骤", dependencies=["step-p1"], accept_degraded=True)
    
    tl.mark_task_degraded("step-p1", output={"status": "degraded_fallback"})
    
    runnable = tl.get_next_runnable_task()
    assert runnable is not None
    assert runnable.step_id == "step-downstream"

def test_loop_controller_retry_limit():
    """测试循环控制器重试熔断"""
    loop = LoopController(loop_name="retry-test", max_retries=2)
    loop.start()
    assert loop.record_retry("网络微抖") == 1
    assert loop.record_retry("再次重试") == 2
    with pytest.raises(LoopExceededMaxRetriesError):
        loop.record_retry("第三次触发熔断")

def test_loop_controller_kill_process_group():
    """测试进程组强杀方法安全调用"""
    assert LoopController.kill_process_group(0) is False
    # 验证向一个无效PID发送强杀能够容错处理
    res = LoopController.kill_process_group(9999999)
    assert isinstance(res, bool)
