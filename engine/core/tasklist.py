"""
任务拆解、DAG 依赖拓扑网与重要度评判引擎 (core/tasklist.py)
特性：
1. 点：支持 Pre-conditions（前置准入检查）与 Post-conditions（后置验收断言）。
2. 线与网：支持有向无环图 (DAG) 依赖推演，支持多分支并发与汇聚门禁 (Join Barrier)。
3. 重要度：P0 (Blocker 熔断), P1 (Major 降级), P2 (Minor 软失败放行)。
"""
from enum import Enum
from typing import List, Dict, Any, Optional, Callable

class TaskPriority(str, Enum):
    P0_BLOCKER = "P0_BLOCKER"   # 阻塞级：失败立即全盘熔断 (Fail-Fast)
    P1_MAJOR = "P1_MAJOR"       # 重要级：失败需重试或走降级分支
    P2_MINOR = "P2_MINOR"       # 辅助级：失败仅记警告日志，不阻塞下游主线任务

class SubTaskStatus(str, Enum):
    """任务状态唯一权威枚举（原 TaskStatus 已合并至此）。"""
    PENDING = "PENDING"
    RUNNING = "RUNNING"
    AWAITING_APPROVAL = "AWAITING_APPROVAL"   # 挂起：等待人工授权
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    SKIPPED = "SKIPPED"
    DEGRADED = "DEGRADED"
    BLOCKED_UPSTREAM_DEGRADED = "BLOCKED_UPSTREAM_DEGRADED"

class SubTask:
    def __init__(
        self,
        step_id: str,
        name: str,
        priority: TaskPriority = TaskPriority.P1_MAJOR,
        assigned_tool: Optional[str] = None,
        dependencies: Optional[List[str]] = None,
        pre_conditions: Optional[List[str]] = None,
        post_conditions: Optional[List[str]] = None,
        verify_commands: Optional[List[str]] = None,
        description: str = "",
        accept_degraded: bool = False
    ):
        self.step_id = step_id
        self.name = name
        self.priority = priority
        self.assigned_tool = assigned_tool
        self.dependencies = dependencies or []
        self.pre_conditions = pre_conditions or []       # 前置准入条件声明
        self.post_conditions = post_conditions or []     # 后置验收标准声明 (Exit Criteria)
        self.verify_commands = verify_commands or []     # stop-wishing-tickets E11/E12: 1:1 可执行验证指令
        self.description = description
        self.accept_degraded = accept_degraded           # 显式接受上游降级声明
        self.status = SubTaskStatus.PENDING
        self.output_result: Optional[Dict[str, Any]] = None
        self.error_message: Optional[str] = None

    def to_dict(self) -> Dict[str, Any]:
        return {
            "step_id": self.step_id,
            "name": self.name,
            "priority": self.priority.value,
            "assigned_tool": self.assigned_tool,
            "dependencies": self.dependencies,
            "pre_conditions": self.pre_conditions,
            "post_conditions": self.post_conditions,
            "verify_commands": self.verify_commands,
            "description": self.description,
            "accept_degraded": self.accept_degraded,
            "status": self.status.value,
            "output_result": self.output_result,
            "error_message": self.error_message
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "SubTask":
        task = cls(
            step_id=data["step_id"],
            name=data["name"],
            priority=TaskPriority(data.get("priority", TaskPriority.P1_MAJOR.value)),
            assigned_tool=data.get("assigned_tool"),
            dependencies=data.get("dependencies", []),
            pre_conditions=data.get("pre_conditions", []),
            post_conditions=data.get("post_conditions", []),
            verify_commands=data.get("verify_commands", []),
            description=data.get("description", ""),
            accept_degraded=data.get("accept_degraded", False)
        )
        task.status = SubTaskStatus(data.get("status", SubTaskStatus.PENDING.value))
        task.output_result = data.get("output_result")
        task.error_message = data.get("error_message")
        return task

class TaskList:
    def __init__(self, plan_id: str):
        self.plan_id = plan_id
        self.tasks: List[SubTask] = []
        self.is_halted: bool = False  # 是否触发全盘熔断
        self.halt_reason: Optional[str] = None

    def add_task(
        self,
        step_id: str,
        name: str,
        priority: TaskPriority = TaskPriority.P1_MAJOR,
        assigned_tool: Optional[str] = None,
        dependencies: Optional[List[str]] = None,
        pre_conditions: Optional[List[str]] = None,
        post_conditions: Optional[List[str]] = None,
        verify_commands: Optional[List[str]] = None,
        description: str = "",
        accept_degraded: bool = False
    ) -> SubTask:
        task = SubTask(
            step_id=step_id,
            name=name,
            priority=priority,
            assigned_tool=assigned_tool,
            dependencies=dependencies,
            pre_conditions=pre_conditions,
            post_conditions=post_conditions,
            verify_commands=verify_commands,
            description=description,
            accept_degraded=accept_degraded
        )
        self.tasks.append(task)
        return task

    def validate_tickets_e11_e12(self) -> Dict[str, Any]:
        """
        引入 stop-wishing-tickets E11/E12 铁律：
        在 DAG 和任务节点中，每写一条验收标准 (post_conditions)，必须配一条机器可跑的验证指令 (verify_commands)。
        杜绝口头验收；没有配可执行检查脚本的节点，一律不准上线投产。
        """
        issues = []
        for task in self.tasks:
            # E11: 检查是否声明了验收断言
            if not task.post_conditions:
                issues.append(f"任务 [{task.step_id}: {task.name}] 违反 E11 铁律：缺失任何明确的 post_conditions 退出验收断言！")
                continue

            # E12: 检查 post_conditions 与 verify_commands 是否 1:1 强绑定
            if len(task.verify_commands) < len(task.post_conditions):
                issues.append(
                    f"任务 [{task.step_id}: {task.name}] 违反 E12 铁律：验收标准与验证指令未 1:1 绑定 "
                    f"(声明了 {len(task.post_conditions)} 条断言，但仅配了 {len(task.verify_commands)} 条 verify_commands)"
                )
        return {
            "is_valid": len(issues) == 0,
            "issues_count": len(issues),
            "issues": issues
        }

    def get_next_runnable_task(self) -> Optional[SubTask]:
        """
        获取就绪前沿任务：
        1. 必须未触发全盘熔断。
        2. 该任务所有依赖必须已成功 COMPLETED，或满足降级放行契约（accept_degraded: true）。
        3. 若上游为 DEGRADED 且下游未声明 accept_degraded，则下游直接短路流转为 BLOCKED_UPSTREAM_DEGRADED（杜绝死等）。
        """
        if self.is_halted:
            return None

        task_map = {t.step_id: t for t in self.tasks}

        # 检查并流转所有 PENDING 任务中由于上游降级而无法推进的节点
        changed = True
        while changed:
            changed = False
            for task in self.tasks:
                if task.status == SubTaskStatus.PENDING:
                    for dep_id in task.dependencies:
                        dep_task = task_map.get(dep_id)
                        if dep_task and dep_task.status == SubTaskStatus.DEGRADED and not task.accept_degraded:
                            task.status = SubTaskStatus.BLOCKED_UPSTREAM_DEGRADED
                            task.error_message = f"上游任务 [{dep_id}] 处于降级状态 (DEGRADED)，且本任务未声明 accept_degraded: true"
                            changed = True
                            break

        for task in self.tasks:
            if task.status == SubTaskStatus.PENDING:
                all_deps_satisfied = True
                for dep_id in task.dependencies:
                    dep_task = task_map.get(dep_id)
                    if not dep_task:
                        all_deps_satisfied = False
                        break
                    if dep_task.status == SubTaskStatus.COMPLETED:
                        continue
                    if dep_task.status == SubTaskStatus.FAILED and dep_task.priority == TaskPriority.P2_MINOR:
                        continue
                    if dep_task.status == SubTaskStatus.DEGRADED and task.accept_degraded:
                        continue
                    all_deps_satisfied = False
                    break
                if all_deps_satisfied:
                    return task
        return None

    def mark_task_success(self, step_id: str, output: Dict[str, Any]) -> None:
        """任务后置验收通过，正式标记成功"""
        task = self._find_task(step_id)
        task.status = SubTaskStatus.COMPLETED
        task.output_result = output

    def mark_task_degraded(self, step_id: str, output: Optional[Dict[str, Any]] = None, note: str = "") -> None:
        """任务降级完成 (DEGRADED)"""
        task = self._find_task(step_id)
        task.status = SubTaskStatus.DEGRADED
        if output:
            task.output_result = output
        if note:
            task.error_message = note

    def mark_task_failed(self, step_id: str, error_message: str) -> bool:
        """
        标记任务失败，并根据其重要度触发熔断或放行
        :return: True 表示触发了全盘熔断；False 表示软失败继续允许其它分支推进
        """
        task = self._find_task(step_id)
        task.status = SubTaskStatus.FAILED
        task.error_message = error_message

        if task.priority == TaskPriority.P0_BLOCKER:
            self.is_halted = True
            self.halt_reason = f"阻塞级任务 [{task.step_id}: {task.name}] 发生失败，触发系统 Fail-Fast 全盘熔断: {error_message}"
            return True
        elif task.priority == TaskPriority.P1_MAJOR:
            # P1 任务失败，依赖它的下游子任务自然无法激活
            return False
        else:
            # P2 辅助任务失败，仅记录错误，完全不影响大局
            return False

    def mark_task_status(self, step_id: str, status: SubTaskStatus, output: Optional[Dict[str, Any]] = None) -> None:
        """兼容旧接口"""
        task = self._find_task(step_id)
        task.status = status
        if output:
            task.output_result = output

    def _find_task(self, step_id: str) -> SubTask:
        for t in self.tasks:
            if t.step_id == step_id:
                return t
        raise KeyError(f"未找到子任务 ID: {step_id}")

    def is_all_completed(self) -> bool:
        return all(t.status in (SubTaskStatus.COMPLETED, SubTaskStatus.SKIPPED) for t in self.tasks)

    def render_ascii_dag(self) -> str:
        """生成人机可读的 DAG 拓扑顺位与状态图"""
        lines = [f"=== 任务拓扑图 (Plan: {self.plan_id}, Halted: {self.is_halted}) ==="]
        for t in self.tasks:
            deps_str = ", ".join(t.dependencies) if t.dependencies else "ROOT"
            icon = "✅" if t.status == SubTaskStatus.COMPLETED else ("❌" if t.status == SubTaskStatus.FAILED else "⏳")
            lines.append(f"  [{icon} {t.step_id}] ({t.priority.value}) {t.name} <-- 依赖: [{deps_str}]")
            if t.pre_conditions:
                lines.append(f"       ├── 准入门禁: {t.pre_conditions}")
            if t.post_conditions:
                lines.append(f"       └── 验收断言: {t.post_conditions}")
        return "\n".join(lines)
