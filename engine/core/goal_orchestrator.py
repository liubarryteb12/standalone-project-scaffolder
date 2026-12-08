"""
自主长程目标编排与睡后执行引擎 (core/goal_orchestrator.py)
专为实现“写好 spec.md -> 编译为阶段 TODO -> 开个 /goal 睡一觉自动完成”而设计。
集成：
1. SpecCompiler (Markdown 规格解析与 TODO.md 实时双向同步)
2. TaskList (DAG 依赖推进、P0/P1/P2 重要度分级与 E11/E12 校验指令执行)
3. CheckpointManager (每步原子落盘，进程重启无损恢复)
4. LoopController (最大重试与超时熔断保护)
5. SafetyHook & AuditHook (切面安全阻断与全量持久化留痕)
"""
import os
import sys
import time
import subprocess
import logging
from typing import Dict, Any, Optional, List, Tuple

logger = logging.getLogger("GoalOrchestrator")

from core.spec_compiler import SpecCompiler
from core.tasklist import TaskList, SubTask, TaskPriority, SubTaskStatus
from core.checkpoint import CheckpointManager
from core.loop_controller import LoopController, LoopExceededMaxRetriesError
from core.hooks import HookManager
from hooks.safety_hook import SafetyHook
from hooks.audit_hook import AuditHook
from hooks.vibe_coding_hook import VibeCodingHook
from core.governance_compiler import GovernanceCompiler
from core.route_validator import RouteValidator
from core.tool_executor import ToolExecutor
from tools.reporting.report_renderer import ReportRenderer

class GoalOrchestrator:
    def __init__(
        self,
        spec_path: str = "spec.md",
        todo_path: str = "TODO.md",
        plan_id: Optional[str] = None,
        workspace_run_dir: Optional[str] = None,
        max_retries_per_step: int = 3,
        timeout_seconds: int = 28800 # 默认支持 8 小时通宵自主运行
    ):
        self.spec_path = spec_path
        self.todo_path = todo_path
        self.plan_id = plan_id or f"goal-{int(time.time())}"
        self.workspace_run_dir = workspace_run_dir or os.path.join("workspace", "runs", self.plan_id)
        self.max_retries_per_step = max_retries_per_step
        self.timeout_seconds = timeout_seconds

        # 核心控制器初始化
        self.hook_mgr = HookManager()
        self.hook_mgr.register_hook(SafetyHook())
        self.hook_mgr.register_hook(AuditHook())
        self.hook_mgr.register_hook(VibeCodingHook())

        self.ckpt_mgr = CheckpointManager()
        self.loop_ctrl = LoopController(
            loop_name=f"loop-{self.plan_id}",
            max_iterations=100,
            timeout_seconds=self.timeout_seconds,
            max_retries=self.max_retries_per_step * 5
        )

        # 保证沙箱三态目录存在
        self.input_dir = os.path.join(self.workspace_run_dir, "00_input")
        self.work_dir = os.path.join(self.workspace_run_dir, "01_work")
        self.output_dir = os.path.join(self.workspace_run_dir, "02_output")
        os.makedirs(self.input_dir, exist_ok=True)
        os.makedirs(self.work_dir, exist_ok=True)
        os.makedirs(self.output_dir, exist_ok=True)

    def run(self) -> Dict[str, Any]:
        """
        全自主过夜运行主循环：
        从 spec.md 解析，驱动 TaskList 推进，实时同步 TODO.md，执行验证指令，完成最终交付。
        """
        logger.info(f"=== 启动 /goal 自主长程目标执行引擎: [{self.plan_id}] ===")
        print("\n" + "=" * 64)
        print(f" 🚀 【/goal 自主长程目标执行引擎已启动】(Plan: {self.plan_id})")
        print(" --------------------------------------------------------")
        print(f" 📖 需求规格: {self.spec_path}")
        print(f" 📋 动态清单: {self.todo_path}")
        print(f" 📁 运行沙箱: {self.workspace_run_dir}")
        print(" 💡 提示：您可以去休息了。系统将自主推进全流程并实时同步 TODO。")
        print("=" * 64 + "\n")

        # 0. 治理宪法与路由完整性前置核验
        gov_compiler = GovernanceCompiler(project_root=PROJECT_ROOT)
        gov_audit = gov_compiler.full_governance_audit()
        if not gov_audit["is_valid"]:
            err_msg = f"治理宪法前置核验未通过: {gov_audit['errors']}"
            logger.critical(err_msg)
            return {"status": "failed", "error": err_msg}

        route_val = RouteValidator(project_root=PROJECT_ROOT)
        route_audit = route_val.validate_all()
        if not route_audit["is_valid"]:
            err_msg = f"路由与参考资产物理完整性核验未通过: {route_audit['errors']}"
            logger.critical(err_msg)
            return {"status": "failed", "error": err_msg}

        # 1. 编译 spec.md
        if not os.path.exists(self.spec_path):
            err_msg = f"未找到指定的需求规格说明书: {self.spec_path}"
            logger.error(err_msg)
            return {"status": "failed", "error": err_msg}

        task_list, spec_meta = SpecCompiler.compile_to_tasklist(self.spec_path, plan_id=self.plan_id)

        # 2. 检查是否有历史断点快照（断电、重启后自动唤醒无损续跑）
        saved_ckpt = self.ckpt_mgr.load_checkpoint(self.plan_id)
        completed_steps = []
        if saved_ckpt:
            completed_steps = saved_ckpt.get("completed_steps", [])
            logger.info(f"发现历史断点快照！自动恢复已完成步骤: {completed_steps}")
            for step_id in completed_steps:
                try:
                    task_list.mark_task_success(step_id, output={"resumed_from_checkpoint": True})
                except KeyError:
                    pass

        # 3. 初始同步一次 TODO.md
        SpecCompiler.sync_to_file(self.todo_path, task_list, spec_meta)

        # 4. 验证 E11/E12 票据规约完备性
        ticket_audit = task_list.validate_tickets_e11_e12()
        if not ticket_audit["is_valid"]:
            logger.warning(f"工单存在未绑定验证指令的节点: {ticket_audit['issues']}")

        # 5. 启动自主收敛执行循环
        self.loop_ctrl.start()
        context_data = {
            "input_dir": self.input_dir,
            "work_dir": self.work_dir,
            "output_dir": self.output_dir,
            "spec_meta": spec_meta
        }

        while not task_list.is_all_completed():
            self.loop_ctrl.next_iteration()

            current_subtask = task_list.get_next_runnable_task()
            if not current_subtask:
                if task_list.is_halted:
                    logger.critical(f"系统触发 Fail-Fast 全盘熔断: {task_list.halt_reason}")
                    break
                else:
                    logger.info("当前无就绪前沿任务，可能等待外部输入或已陷入死锁。")
                    break

            step_id = current_subtask.step_id
            logger.info(f"--> [正在推进] {step_id}: {current_subtask.name} ({current_subtask.priority.value})")

            # 实时更新 TODO.md 状态为 🏃 执行中
            SpecCompiler.sync_to_file(self.todo_path, task_list, spec_meta, active_step_id=step_id)

            # 执行该子任务
            step_success, exec_result, error_msg = self._execute_subtask(current_subtask, context_data)

            if step_success:
                task_list.mark_task_success(step_id, output=exec_result)
                completed_steps.append(step_id)
                # 每步成功立即原子落盘检查点
                self.ckpt_mgr.save_checkpoint(
                    task_id=self.plan_id,
                    current_step=step_id,
                    task_status="RUNNING",
                    context_data=context_data,
                    completed_steps=completed_steps
                )
                logger.info(f"✅ 子任务 [{step_id}] 顺利完成并通过验证！")
            else:
                is_halted = task_list.mark_task_failed(step_id, error_message=error_msg)
                logger.error(f"❌ 子任务 [{step_id}] 推进失败: {error_msg}")
                if is_halted:
                    logger.critical(f"阻塞级任务失败，停止自主推进！")
                    break

            # 同步最新完成状态至 TODO.md
            SpecCompiler.sync_to_file(self.todo_path, task_list, spec_meta)

        # 6. 收尾与交付判定
        all_done = task_list.is_all_completed()
        SpecCompiler.sync_to_file(self.todo_path, task_list, spec_meta)

        if all_done:
            logger.info("🎉 恭喜！所有阶段任务均已 100% 达成，生成最终交付结题报告！")
            # 渲染自包含结题报告
            report_file = os.path.join(self.workspace_run_dir, "REPORT_RECEIPT.html")
            ReportRenderer.render_html_report(
                order_id=self.plan_id,
                category="自主长程目标 (/goal)",
                duration=self.loop_ctrl.elapsed_time,
                persona="autonomous_orchestrator",
                completed_at=time.strftime("%Y-%m-%d %H:%M:%S"),
                summary_stats={
                    "total_tasks": len(task_list.tasks),
                    "completed_tasks": len(completed_steps),
                    "elapsed_seconds": self.loop_ctrl.elapsed_time
                },
                conclusion=f"由 spec.md 编译的所有阶段子任务已全自动化完成，各项退出标准与机器验证指令全部 PASS！",
                deliverables=[
                    {"name": "动态执行清单", "type": "Markdown", "path": self.todo_path, "spec": "100% 全部勾选"},
                    {"name": "产物交付目录", "type": "文件夹", "path": self.output_dir, "spec": "退出验收通过"}
                ],
                output_file_path=report_file
            )
            # 清理临时断点
            self.ckpt_mgr.delete_checkpoint(self.plan_id)
            print("\n" + "=" * 64)
            print(" 🟢  🟢  🟢  【 睡 醒 了 ！ 所 有 任 务 已 全 部 完 成 】  🟢  🟢  🟢 ")
            print("=" * 64)
            print(f" 目标项目: {spec_meta.get('title')}")
            print(f" 耗时: {self.loop_ctrl.elapsed_time:.1f} 秒 | 任务总数: {len(task_list.tasks)} 全部绿灯！")
            print(f" 交付报告: {report_file}")
            print("=" * 64 + "\n")
            return {"status": "success", "report": report_file, "plan_id": self.plan_id}
        else:
            print("\n" + "=" * 64)
            print(" 🔴  【 执 行 中 断 或 需 要 关 注 】")
            print("=" * 64)
            print(f" 中断原因: {task_list.halt_reason or '存在未完成步骤'}")
            print(f" 断点检查点已完整保存，唤醒重新启动即可继续推进！")
            print("=" * 64 + "\n")
            return {"status": "halted", "reason": task_list.halt_reason, "plan_id": self.plan_id}

    def _execute_subtask(self, task: SubTask, context: Dict[str, Any]) -> Tuple[bool, Dict[str, Any], str]:
        """执行单个子任务并严格跑通验证指令"""
        step_id = task.step_id
        tool_name = task.assigned_tool

        # 1. 切面前置安全拦截
        if not self.hook_mgr.trigger_pre_tool_call(self.plan_id, tool_name or "native_step", {"task": task.name}):
            return False, {}, "被 SafetyHook 安全拦截"

        exec_res = {}

        # 2. 如果指定了白名单工具，通过 ToolExecutor 执行
        if tool_name:
            tool_args = {
                "input_dir": self.input_dir,
                "work_dir": self.work_dir,
                "output_dir": self.output_dir
            }
            exec_res = ToolExecutor.execute(tool_name, tool_args, context=context)
            if exec_res.get("status") not in ("success", None):
                return False, exec_res, f"工具调用返回失败: {exec_res.get('message') or exec_res.get('error')}"

        # 3. 严格执行 stop-wishing-tickets E12 机器验证指令 (verify_commands)
        if task.verify_commands:
            for cmd in task.verify_commands:
                cmd_clean = cmd.strip()
                if not cmd_clean or cmd_clean.startswith("python -c \"pass\""):
                    continue

                logger.info(f"[{step_id}] 正在执行机器退出验证指令: `{cmd_clean}` ...")
                try:
                    # 在子进程中执行验证命令
                    proc = subprocess.run(
                        cmd_clean,
                        shell=True,
                        cwd=PROJECT_ROOT,
                        capture_output=True,
                        text=True, encoding="utf-8", errors="replace",
                        timeout=60
                    )
                    if proc.returncode != 0:
                        err_detail = proc.stderr.strip() or proc.stdout.strip()
                        return False, {}, f"验证指令退出码异常 ({proc.returncode}): {err_detail}"
                except subprocess.TimeoutExpired:
                    return False, {}, f"验证指令执行超时 (60s): {cmd_clean}"
                except Exception as e:
                    return False, {}, f"验证指令调用异常: {str(e)}"

        # 4. 切面后置审计留痕
        self.hook_mgr.trigger_post_tool_call(self.plan_id, tool_name or "native_step", {"task": task.name}, exec_res)
        return True, exec_res, ""

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
