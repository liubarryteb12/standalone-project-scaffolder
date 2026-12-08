"""
单测：DAG 拓扑网推演、重要度评判与前置/后置门禁熔断测试
"""
import os
import sys
import pytest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from core.tasklist import TaskList, TaskPriority, SubTaskStatus

def test_point_line_network_dag_flow():
    """测试由点到线再到网（分叉与汇聚门禁）的推进逻辑"""
    tl = TaskList(plan_id="data-pipeline-001")
    
    # 根节点：点
    tl.add_task(
        step_id="step-01",
        name="校验输入元数据",
        priority=TaskPriority.P0_BLOCKER,
        pre_conditions=["元数据文件路径非空"],
        post_conditions=["元数据JSON格式合法且包含record_id"]
    )
    # 分叉：网 (两个并发分支)
    tl.add_task(
        step_id="step-02a",
        name="分表A数据清洗转换",
        priority=TaskPriority.P1_MAJOR,
        dependencies=["step-01"],
        post_conditions=["clean_a.csv 大小 > 0"]
    )
    tl.add_task(
        step_id="step-02b",
        name="分表B数据清洗转换",
        priority=TaskPriority.P1_MAJOR,
        dependencies=["step-01"],
        post_conditions=["clean_b.csv 大小 > 0"]
    )
    # 汇聚：网 (必须两路清洗都完成)
    tl.add_task(
        step_id="step-03",
        name="多源数据关联汇聚与校验",
        priority=TaskPriority.P0_BLOCKER,
        dependencies=["step-02a", "step-02b"],
        post_conditions=["merged.parquet 校验通过且生成索引"]
    )

    # 1. 初始只有 step-01 可跑
    t1 = tl.get_next_runnable_task()
    assert t1.step_id == "step-01"
    
    # 2. step-01 验收通过后，step-02a 和 step-02b 均就绪
    tl.mark_task_success("step-01", {"status": "ok"})
    ready_tasks = []
    t_next = tl.get_next_runnable_task()
    assert t_next.step_id in ("step-02a", "step-02b")
    
    # 完成 02a，此时 03 仍然不能跑（因为 02b 还没完成！）
    tl.mark_task_success("step-02a", {"clean_r1": "ok"})
    t_next_2 = tl.get_next_runnable_task()
    assert t_next_2.step_id == "step-02b"  # 汇聚门禁死卡！
    
    # 完成 02b 后，汇聚通过，step-03 就绪
    tl.mark_task_success("step-02b", {"clean_r2": "ok"})
    t_join = tl.get_next_runnable_task()
    assert t_join.step_id == "step-03"

def test_p0_blocker_triggers_fail_fast():
    """测试 P0 阻塞级任务失败时立即全盘熔断，下游绝不执行"""
    tl = TaskList(plan_id="critical-flow")
    tl.add_task(step_id="step-init", name="数据库鉴权与挂载", priority=TaskPriority.P0_BLOCKER)
    tl.add_task(step_id="step-work", name="核心数据写入", priority=TaskPriority.P0_BLOCKER, dependencies=["step-init"])

    # 标记 P0 任务失败
    halted = tl.mark_task_failed("step-init", "数据库连接超时(500)")
    assert halted is True
    assert tl.is_halted is True
    assert "全盘熔断" in tl.halt_reason
    
    # 熔断后，后续任务绝无可能获取到执行权
    assert tl.get_next_runnable_task() is None

def test_p2_minor_failure_does_not_halt():
    """测试 P2 辅助任务失败时软失败放行，不阻断主线任务"""
    tl = TaskList(plan_id="minor-flow")
    tl.add_task(step_id="step-p2", name="发送预警飞书卡片", priority=TaskPriority.P2_MINOR)
    tl.add_task(step_id="step-main", name="核心计算任务", priority=TaskPriority.P0_BLOCKER, dependencies=["step-p2"])

    # P2 失败
    halted = tl.mark_task_failed("step-p2", "飞书 Webhook 偶发网络超时")
    assert halted is False
    assert tl.is_halted is False
    
    # P2 失败被视为可容忍，下游任务依然可以就绪执行
    next_task = tl.get_next_runnable_task()
    assert next_task.step_id == "step-main"


def test_status_enum_single_source_of_truth():
    """状态枚举统一：SubTaskStatus 为唯一权威来源，fsm_checkpoint.TaskStatus 只是兼容别名"""
    import importlib

    from core.fsm_checkpoint import TaskStatus, StateMachine
    from core.tasklist import SubTaskStatus

    # AWAITING_APPROVAL 已合并进权威枚举
    assert hasattr(SubTaskStatus, "AWAITING_APPROVAL")
    assert SubTaskStatus.AWAITING_APPROVAL.value == "AWAITING_APPROVAL"

    # TaskStatus 是同一个枚举对象，而非重复定义
    assert TaskStatus is SubTaskStatus

    # 两个兼容别名文件均可正常导入并透出同一枚举
    checkpoint_mod = importlib.import_module("core.checkpoint")
    state_machine_mod = importlib.import_module("core.state_machine")
    assert hasattr(checkpoint_mod, "CheckpointManager")
    assert state_machine_mod.TaskStatus is SubTaskStatus

    # 状态机仍可完成 PENDING -> RUNNING -> AWAITING_APPROVAL 流转
    fsm = StateMachine(task_id="enum-test")
    assert fsm.transition_to(SubTaskStatus.RUNNING) is True
    assert fsm.transition_to(SubTaskStatus.AWAITING_APPROVAL) is True
