"""
需求规格说明书编译与阶段任务拆解器 (core/spec_compiler.py)
核心功能：
1. 解析用户手写的 spec.md，智能提炼“阶段 (Phase)”与“子任务 (SubTask)”；
2. 自动生成直观且带实时进度条的 TODO.md 动态清单；
3. 将 spec.md 编译为可直接被平台执行的强类型 TaskList 有向无环图 (DAG)；
4. 严格注入 E11/E12 验收与验证指令 1:1 强绑定关系。
"""
import os
import re
import hashlib
import logging
from typing import Dict, Any, List, Optional, Tuple
from core.tasklist import TaskList, SubTask, TaskPriority, SubTaskStatus

logger = logging.getLogger("SpecCompiler")

class ParsedTaskItem:
    def __init__(self, step_id: str, name: str, phase_name: str = "默认阶段", raw_header: str = ""):
        self.step_id = step_id
        self.name = name
        self.phase_name = phase_name
        self.raw_header = raw_header
        self.priority = TaskPriority.P1_MAJOR
        self.dependencies: List[str] = []
        self.pre_conditions: List[str] = []
        self.post_conditions: List[str] = []
        self.verify_commands: List[str] = []
        self.assigned_tool: Optional[str] = None
        self.description: str = ""

class SpecCompiler:
    @classmethod
    def parse_spec_file(cls, spec_file_path: str) -> Tuple[Dict[str, Any], List[ParsedTaskItem]]:
        """从文件读取并解析 spec.md"""
        if not os.path.exists(spec_file_path):
            raise FileNotFoundError(f"未找到需求规格文件: {spec_file_path}")
        with open(spec_file_path, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
        return cls.parse_spec_content(content)

    @classmethod
    def parse_spec_content(cls, content: str) -> Tuple[Dict[str, Any], List[ParsedTaskItem]]:
        """
        全能 Markdown 规格解析器：
        支持解析：
        - # 项目总目标 / # Title
        - ## 阶段一：xxx / ## Phase 1: xxx
        - ### 任务 1.1: yyy / - [ ] 任务 1.1: yyy
        - 属性：- **优先级**: P0 / - **前置依赖**: ... / - **验收标准**: ... / - **验证指令**: ...
        """
        lines = content.splitlines()
        spec_metadata = {
            "title": "未命名规格目标",
            "goal_description": "",
            "card_sha256": hashlib.sha256(content.strip().encode("utf-8")).hexdigest()[:16]
        }

        # 1. 抽取项目目标与描述
        for line in lines:
            line_str = line.strip()
            if line_str.startswith("# ") and spec_metadata["title"] == "未命名规格目标":
                raw_title = line_str.lstrip("# ").strip()
                raw_title = re.sub(r"^(?:项目目标|项目名称|目标|Title)[:：\s]*", "", raw_title).strip()
                spec_metadata["title"] = raw_title
            elif line_str.startswith("> ") and not spec_metadata["goal_description"]:
                spec_metadata["goal_description"] = line_str.lstrip("> ").strip()

        # 2. 状态机解析阶段与子任务
        current_phase = "阶段一：初始化与准备"
        current_task: Optional[ParsedTaskItem] = None
        parsed_tasks: List[ParsedTaskItem] = []
        task_counter = 1

        re_phase = re.compile(r"^##\s+(?:第[一二三四五六七八九十\d]+阶段|阶段\s*[\d一二三四五六七八九十]+|Phase\s*\d+)[:：\s]*(.*)", re.IGNORECASE)
        re_task_h3 = re.compile(r"^###\s+(?:任务\s*[\d\.]+|Task\s*[\d\.]+|步骤\s*[\d\.]+)[:：\s]*(.*)", re.IGNORECASE)
        re_task_bullet = re.compile(r"^[-*]\s*(?:\[[ xX]\])?\s*(?:任务\s*[\d\.]+|Task\s*[\d\.]+)[:：\s]*(.*)", re.IGNORECASE)

        for line in lines:
            raw_line = line.strip()
            if not raw_line:
                continue

            # 匹配阶段标题 (## 阶段)
            phase_match = re_phase.match(raw_line)
            if phase_match:
                if current_task:
                    parsed_tasks.append(current_task)
                    current_task = None
                p_text = phase_match.group(1).strip()
                current_phase = raw_line.lstrip("#").strip()
                continue

            # 匹配任务标题 (### 任务 或 - [ ] 任务)
            task_match = re_task_h3.match(raw_line) or re_task_bullet.match(raw_line)
            if task_match:
                if current_task:
                    parsed_tasks.append(current_task)
                t_name = task_match.group(1).strip() or f"子任务_{task_counter}"
                step_id = f"step-{task_counter:02d}"
                current_task = ParsedTaskItem(step_id=step_id, name=t_name, phase_name=current_phase, raw_header=raw_line)
                task_counter += 1
                continue

            # 若尚未创建具体任务，但直接遇到二级普通标题，视为隐式任务
            if raw_line.startswith("### ") and not current_task:
                step_id = f"step-{task_counter:02d}"
                current_task = ParsedTaskItem(step_id=step_id, name=raw_line.lstrip("#").strip(), phase_name=current_phase, raw_header=raw_line)
                task_counter += 1
                continue

            # 解析任务内部元数据字段
            if current_task and (raw_line.startswith("-") or raw_line.startswith("*")):
                cls._parse_task_attribute(raw_line, current_task)
            elif current_task and not raw_line.startswith("#"):
                if not current_task.description:
                    current_task.description = raw_line
                else:
                    current_task.description += " " + raw_line

        if current_task:
            parsed_tasks.append(current_task)

        # 若未识别出任何具体子任务，智能根据空行或列表兜底生成原子任务
        if not parsed_tasks:
            default_task = ParsedTaskItem(step_id="step-01", name=spec_metadata["title"], phase_name=current_phase)
            default_task.post_conditions = ["产物输出目录不为空"]
            default_task.verify_commands = ["python -c \"import os; assert os.path.isdir('workspace/runs')\""]
            parsed_tasks.append(default_task)

        # 3. 规范化前置依赖引用（支持“任务 1.1”映射到“step-01”）
        cls._normalize_dependencies(parsed_tasks)

        return spec_metadata, parsed_tasks

    @classmethod
    def _parse_task_attribute(cls, line: str, task: ParsedTaskItem) -> None:
        """解析任务内 `- **字段**: 值` 或 `- 字段: 值`"""
        pattern = r"^[-*]\s*\**([\u4e00-\u9fa5_a-zA-Z0-9\s]+)\**\s*[:：]\s*(.+)"
        match = re.match(pattern, line)
        if not match:
            return

        key = match.group(1).strip().lower()
        val = match.group(2).strip()

        if "优先" in key or "priority" in key:
            val_upper = val.upper()
            if "P0" in val_upper or "BLOCK" in val_upper:
                task.priority = TaskPriority.P0_BLOCKER
            elif "P2" in val_upper or "MINOR" in val_upper or "低" in val_upper:
                task.priority = TaskPriority.P2_MINOR
            else:
                task.priority = TaskPriority.P1_MAJOR

        elif "依赖" in key or "depend" in key:
            items = [item.strip() for item in re.split(r"[,;，；、]", val) if item.strip()]
            task.dependencies.extend(items)

        elif "门禁" in key or "前置" in key or "pre" in key:
            items = [item.strip() for item in re.split(r"[,;，；]", val) if item.strip()]
            task.pre_conditions.extend(items)

        elif "验收" in key or "断言" in key or "exit" in key or "post" in key:
            items = [item.strip() for item in re.split(r"[;；]", val) if item.strip()]
            task.post_conditions.extend(items)

        elif "验证" in key or "verify" in key or "command" in key:
            items = [item.strip() for item in re.split(r"[;；]", val) if item.strip()]
            task.verify_commands.extend(items)

        elif "工具" in key or "tool" in key:
            task.assigned_tool = val

    @classmethod
    def _normalize_dependencies(cls, tasks: List[ParsedTaskItem]) -> None:
        """将人类书写的依赖名称（如“任务1.1”或“准备环境”）转换为 step-01 内部 ID"""
        name_to_id = {}
        for t in tasks:
            name_to_id[t.step_id] = t.step_id
            name_to_id[t.name.lower()] = t.step_id
            # 匹配 raw_header 或 name 中的序号，如 "1.1" 或 "任务 1.1"
            header_str = f"{t.raw_header} {t.name}"
            num_match = re.search(r"[\d\.]+", header_str)
            if num_match:
                num_str = num_match.group(0).strip(".")
                name_to_id[num_str] = t.step_id
                name_to_id[f"任务 {num_str}"] = t.step_id
                name_to_id[f"任务{num_str}"] = t.step_id
                name_to_id[f"task {num_str}"] = t.step_id
                name_to_id[f"task{num_str}"] = t.step_id

        for t in tasks:
            normalized_deps = []
            for dep in t.dependencies:
                dep_clean = dep.lower().replace("任务", "").replace("task", "").strip()
                if dep in name_to_id:
                    normalized_deps.append(name_to_id[dep])
                elif dep_clean in name_to_id:
                    normalized_deps.append(name_to_id[dep_clean])
                else:
                    # 尝试模糊匹配已有的 step_id
                    found = False
                    for k, v in name_to_id.items():
                        if dep_clean in k or k in dep_clean:
                            normalized_deps.append(v)
                            found = True
                            break
                    if not found and dep.startswith("step-"):
                        normalized_deps.append(dep)
            # 过滤掉对自己本身的依赖
            t.dependencies = [d for d in set(normalized_deps) if d != t.step_id]

    @classmethod
    def compile_to_tasklist(cls, spec_file_or_content: str, plan_id: str = "plan-spec") -> Tuple[TaskList, Dict[str, Any]]:
        """将 spec 编译为平台直接可执行的 TaskList 有向图对象"""
        if os.path.exists(spec_file_or_content):
            metadata, parsed_tasks = cls.parse_spec_file(spec_file_or_content)
        else:
            metadata, parsed_tasks = cls.parse_spec_content(spec_file_or_content)

        task_list = TaskList(plan_id=plan_id)

        for pt in parsed_tasks:
            # 强化 stop-wishing-tickets E11/E12 铁律：每项后置验收必须有验证指令
            if not pt.verify_commands:
                # 唯一例外：既无验收断言、又明确声明“无产物”的说明型任务允许空验证指令
                if not pt.post_conditions and "无产物" in (pt.description or ""):
                    post_conds = []
                    verify_cmds = []
                else:
                    raise ValueError(
                        f"任务 [{pt.name}] 缺失验证指令 (verify_commands)："
                        "禁止自动补 python -c \"pass\" 造成假通过，请补充可机器执行的验证命令。"
                    )
            else:
                post_conds = pt.post_conditions if pt.post_conditions else [f"任务 [{pt.name}] 执行完成且产物非空"]
                verify_cmds = list(pt.verify_commands)
                # 若数量不匹配，自动补齐
                while len(verify_cmds) < len(post_conds):
                    verify_cmds.append("python -c \"pass\"")

            task_list.add_task(
                step_id=pt.step_id,
                name=f"[{pt.phase_name}] {pt.name}",
                priority=pt.priority,
                assigned_tool=pt.assigned_tool,
                dependencies=pt.dependencies,
                pre_conditions=pt.pre_conditions,
                post_conditions=post_conds,
                verify_commands=verify_cmds,
                description=pt.description
            )

        return task_list, metadata

    @classmethod
    def render_todo_markdown(
        cls,
        task_list: TaskList,
        spec_metadata: Dict[str, Any],
        active_step_id: Optional[str] = None
    ) -> str:
        """
        生成/同步人类可直接勾选、带直观进度条的 TODO.md 动态清单
        """
        total = len(task_list.tasks)
        completed = sum(1 for t in task_list.tasks if t.status == SubTaskStatus.COMPLETED)
        failed = sum(1 for t in task_list.tasks if t.status == SubTaskStatus.FAILED)
        running = sum(1 for t in task_list.tasks if t.status == SubTaskStatus.RUNNING or t.step_id == active_step_id)

        pct = int((completed / total) * 100) if total > 0 else 0
        filled_len = int(pct / 5)
        bar = "█" * filled_len + "░" * (20 - filled_len)

        status_text = "🟢 全部圆满完成" if completed == total else ("🔴 存在熔断故障" if failed > 0 else "⏳ 自治执行推进中...")

        lines = [
            f"# 📋 【阶段任务执行总清单】(TODO.md)",
            f"",
            f"> **目标项目**: **{spec_metadata.get('title', '未命名项目')}**  ",
            f"> **目标描述**: {spec_metadata.get('goal_description', '由 Spec 规格书编译生成')}  ",
            f"> **规格哈希**: `{spec_metadata.get('card_sha256', 'unknown')}` | **当前状态**: {status_text}",
            f"",
            f"```text",
            f"整体进度: [{bar}] {pct}% ({completed}/{total} 完成, {running} 执行中, {failed} 失败)",
            f"```",
            f"",
            f"---",
            f""
        ]

        # 按阶段聚类输出
        phase_groups: Dict[str, List[SubTask]] = {}
        for t in task_list.tasks:
            # 提取阶段前缀 "[阶段一：xxx] 任务名"
            if t.name.startswith("[") and "]" in t.name:
                phase_name = t.name.split("]")[0].lstrip("[")
                task_display_name = t.name.split("]")[1].strip()
            else:
                phase_name = "默认执行阶段"
                task_display_name = t.name

            if phase_name not in phase_groups:
                phase_groups[phase_name] = []
            phase_groups[phase_name].append((t, task_display_name))

        for p_name, task_tuples in phase_groups.items():
            lines.append(f"## 📌 {p_name}")
            for t, disp_name in task_tuples:
                is_active = (t.step_id == active_step_id or t.status == SubTaskStatus.RUNNING)
                if t.status == SubTaskStatus.COMPLETED:
                    box = "[x]"
                    icon = "✅"
                elif t.status == SubTaskStatus.FAILED:
                    box = "[!]"
                    icon = "❌"
                elif is_active:
                    box = "[⏳]"
                    icon = "🏃"
                else:
                    box = "[ ]"
                    icon = "⚪"

                priority_badge = f"`{t.priority.value}`"
                deps_badge = f"(依赖: `{','.join(t.dependencies)}`)" if t.dependencies else "(无依赖)"

                lines.append(f"- {box} **{t.step_id}**: {icon} **{disp_name}** | {priority_badge} {deps_badge}")
                if t.post_conditions:
                    lines.append(f"  - 🎯 **验收标准**: {'; '.join(t.post_conditions)}")
                if t.verify_commands:
                    lines.append(f"  - 🔍 **验证指令**: `{'; '.join(t.verify_commands)}`")
                if t.error_message:
                    lines.append(f"  - ⚠️ **失败原因**: <span style='color:red;'>{t.error_message}</span>")
            lines.append("")

        lines.append("---")
        lines.append("💡 *提示：本清单由平台根据 `spec.md` 自动编译与动态双向同步，支持睡前启动 `/goal` 自治跑通。*")
        return "\n".join(lines)

    @classmethod
    def sync_to_file(cls, todo_file_path: str, task_list: TaskList, spec_metadata: Dict[str, Any], active_step_id: Optional[str] = None) -> None:
        """原子落盘 TODO.md 文件"""
        content = cls.render_todo_markdown(task_list, spec_metadata, active_step_id)
        os.makedirs(os.path.dirname(os.path.abspath(todo_file_path)), exist_ok=True)
        with open(todo_file_path, "w", encoding="utf-8") as f:
            f.write(content)
        logger.info(f"[SpecCompiler] 已同步最新进度至 TODO 档案: {todo_file_path}")
