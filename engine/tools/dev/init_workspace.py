"""
一键工作区与工程脚手架初始化中枢 (tools/dev/init_workspace.py)
用于人类或 AI Agent 在开启任何全新项目时，一秒钟自动铺设标准的“四象限物理目录”
与“单线贯通·人机共识”契约骨架，集成项目专有规范模版与索引检索中枢。
"""
import os
import sys
import shutil
import argparse
import logging
from typing import Dict, Any, Optional

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

logger = logging.getLogger("WorkspaceScaffold")

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

TODO_TEMPLATE = """# 【项目推进唯一主线清单】{project_name}

> **执行原则**：一条线拉到底 · 人类随时可写可覆写 · AI 原生通读与执行 · 机器断言严苛验真  
> **当前进度**：[░░░░░░░░░░] 0% (0/{total_steps} 步骤已完成)

---

## 阶段 1：需求对齐与只读输入环境准备
- [ ] step-01: 校验客户原始输入数据完整性
  - 怎么算成功: python -c "import os; assert os.path.exists('workspace/01_收件箱_放客户文件')"
  - 产物归宿: workspace/runs/{plan_id}/00_input/input_manifest.json
- [ ] step-02: 构建初始化分析沙箱与三态环境
  - 怎么算成功: python -c "import os; assert os.path.exists('workspace/runs/{plan_id}/01_work')"
  - 产物归宿: workspace/runs/{plan_id}/01_work/.sandbox_ready

## 阶段 2：确定性业务计算与产物生成
- [ ] step-03: 执行核心算法处理流水线
  - 怎么算成功: python -c "import os; assert os.path.exists('workspace/runs/{plan_id}/02_output/result.csv') and os.path.getsize('workspace/runs/{plan_id}/02_output/result.csv') > 0"
  - 产物归宿: workspace/runs/{plan_id}/02_output/result.csv
- [ ] step-04: 渲染高保真矢量可视化图件 (300DPI)
  - 怎么算成功: python -c "import os; assert os.path.exists('workspace/runs/{plan_id}/02_output/figure.png')"
  - 产物归宿: workspace/runs/{plan_id}/02_output/figure.png

## 阶段 3：自包含交付结题报告与成果封箱
- [ ] step-05: 渲染独立自包含 HTML 结题报告
  - 怎么算成功: python -c "import os; assert os.path.exists('workspace/runs/{plan_id}/02_output/index.html')"
  - 产物归宿: workspace/runs/{plan_id}/02_output/index.html
- [ ] step-06: 最终成果打包压缩移入发件箱
  - 怎么算成功: python -c "import os; assert os.path.exists('workspace/02_发件箱_给客户成品/{plan_id}_deliverable.zip')"
  - 产物归宿: workspace/02_发件箱_给客户成品/{plan_id}_deliverable.zip
"""

SPEC_TEMPLATE = """# 需求规格说明书 (spec.md) - {project_name}

## 1. 目标概述
- **项目代号**: {plan_id}
- **业务类型**: {pipeline_type}
- **交付目标**: 全自动执行数据清洗、模型分析、生成 300DPI 图件与自包含结题报告。

## 2. 约束与红线
- 严格遵循四象限工作区隔离，原始数据绝对只读；
- 中间草稿全部收敛在 `01_work/`，随用随清；
- 最终产物必须通过 E12 机器退出断言验证，严禁虚假打勾；
- 业务逻辑开发必须查阅 `references/INDEX.yaml` 中登记的专有业务规范。

## 3. 台账纪律
- 大方向调整（框架级、里程碑级）必须先登记到 `ledger/milestones/`，未登记不许开工；
- 小任务与细节优化必须先登记到 `ledger/tasks/`，未登记不许开工；
- 台账登记统一使用 `python tools/dev/ledger_cli.py add-milestone / add-task`，验收命令不绿不许关闭。
"""

PROJECT_RULE_TEMPLATE = """# 【{project_name}】项目专有工作规范与业务准则
> 登记 ID: ref-doc-{project_slug}-rules  
> 归档位置: references/docs/{project_slug}_rules.md

---

## 一、 业务计算与处理红线
1. **数据舍入与精度**：浮点计算结果必须显式限定精度，禁止使用未定义的浮点比较；
2. **缺失值处理策略**：遇到空值必须阻断抛出异常，严禁隐式静默填充零值；
3. **输出命名规范**：最终产物文件名统一采用小写中划线命名。

## 二、 交付物质量验收标准
1. 报告必须自包含，离线双击可浏览；
2. 产物交付前必须由机器计算并登记 SHA-256 哈希值；
3. 严格禁止将中间草稿留在交付物区中。
"""

PROJECT_INDEX_TEMPLATE = """# 参考资产与规范总索引 (references/INDEX.yaml)
version: "1.0.0"

references:
  - id: "ref-doc-{project_slug}-rules"
    category: "doc"
    path: "references/docs/{project_slug}_rules.md"
    title: "{project_name} 专有业务规范与验收红线"
    description: "本项目的核心算法标准、数据精度与业务红线定义"
    applicable_tags:
      - "rules"
      - "standard"
      - "{project_slug}"
    bound_skills: []
"""


class WorkspaceScaffolder:
    def __init__(self, target_dir: str, project_name: str = "New_Project", pipeline_type: str = "general", standalone: bool = False):
        self.target_dir = os.path.abspath(target_dir)
        self.project_name = project_name
        self.project_slug = project_name.lower().replace(" ", "_").replace("-", "_")
        self.pipeline_type = pipeline_type
        self.standalone = standalone
        self.plan_id = f"PLAN_{project_name.upper().replace(' ', '_').replace('-', '_')}"

    def scaffold(self) -> Dict[str, Any]:
        """执行物理四象限骨架与契约文件的完整初始化"""
        logger.info(f"开始初始化标准工作区: {self.target_dir} (standalone={self.standalone})")
        os.makedirs(self.target_dir, exist_ok=True)

        created_dirs = []
        created_files = []

        # 1. 规划标准四象限目录
        quadrant_dirs = [
            # 象限一：顶层规约与单线流区
            "",
            "references/docs",
            "references/snippets",
            "references/projects",
            "project_skills",
            # 象限二：确定性引擎与质量工具区
            "core",
            "tools/dev",
            "schemas",
            "hooks",
            # 象限三：物理数据沙箱区
            "workspace/01_收件箱_放客户文件",
            "workspace/02_发件箱_给客户成品",
            "workspace/references_db",
            f"workspace/runs/{self.plan_id}/00_input",
            f"workspace/runs/{self.plan_id}/01_work",
            f"workspace/runs/{self.plan_id}/02_output",
            # 象限四：审计与长期记忆区
            "storage/logs",
            "storage/checkpoints",
            "storage/baselines",
            "ledger/pitfalls",
            "ledger/success",
            "ledger/milestones",
            "ledger/tasks",
        ]

        for rel_d in quadrant_dirs:
            full_d = os.path.join(self.target_dir, rel_d)
            if not os.path.exists(full_d):
                os.makedirs(full_d, exist_ok=True)
                created_dirs.append(rel_d)
            # 在叶子目录放入 .gitkeep
            if rel_d and not os.path.exists(os.path.join(full_d, ".gitkeep")):
                with open(os.path.join(full_d, ".gitkeep"), "w", encoding="utf-8") as f:
                    f.write("")
                created_files.append(f"{rel_d}/.gitkeep")

        # 2. 生成第一象限单线主表：TODO.md
        todo_path = os.path.join(self.target_dir, "TODO.md")
        if not os.path.exists(todo_path):
            with open(todo_path, "w", encoding="utf-8") as f:
                f.write(TODO_TEMPLATE.format(project_name=self.project_name, plan_id=self.plan_id, total_steps=6))
            created_files.append("TODO.md")

        # 3. 生成第一象限需求契约：spec.md
        spec_path = os.path.join(self.target_dir, "spec.md")
        if not os.path.exists(spec_path):
            with open(spec_path, "w", encoding="utf-8") as f:
                f.write(SPEC_TEMPLATE.format(project_name=self.project_name, plan_id=self.plan_id, pipeline_type=self.pipeline_type))
            created_files.append("spec.md")

        # 4. 生成项目专有工作规范与权威索引：references/INDEX.yaml & references/docs/
        index_yaml_path = os.path.join(self.target_dir, "references", "INDEX.yaml")
        if not os.path.exists(index_yaml_path):
            with open(index_yaml_path, "w", encoding="utf-8") as f:
                f.write(PROJECT_INDEX_TEMPLATE.format(project_name=self.project_name, project_slug=self.project_slug))
            created_files.append("references/INDEX.yaml")

        rule_doc_path = os.path.join(self.target_dir, "references", "docs", f"{self.project_slug}_rules.md")
        if not os.path.exists(rule_doc_path):
            with open(rule_doc_path, "w", encoding="utf-8") as f:
                f.write(PROJECT_RULE_TEMPLATE.format(project_name=self.project_name, project_slug=self.project_slug))
            created_files.append(f"references/docs/{self.project_slug}_rules.md")

        # 4.5 生成验收标准台账空账文件 (里程碑台账与任务台账)
        for ledger_rel in ["ledger/milestones/entries.jsonl", "ledger/tasks/entries.jsonl"]:
            ledger_file_path = os.path.join(self.target_dir, ledger_rel.replace("/", os.sep))
            if not os.path.exists(ledger_file_path):
                with open(ledger_file_path, "w", encoding="utf-8") as f:
                    f.write("")
                created_files.append(ledger_rel)

        # 5. 若启用 standalone 独立实例化模式，复印核心引擎与宪法
        if self.standalone and self.target_dir != PROJECT_ROOT:
            engine_dirs = ["core", "schemas", "hooks", "governance", "tools/dev", "tests", "skills", "project_skills", ".agents/skills"]
            for ed in engine_dirs:
                src_d = os.path.join(PROJECT_ROOT, ed)
                dst_d = os.path.join(self.target_dir, ed)
                if os.path.exists(src_d):
                    shutil.copytree(src_d, dst_d, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"))
                    created_files.append(f"{ed}/ (engine module)")

            root_engine_files = [
                "SPEC.md", "AGENT.md", "AGENTS.md", "CLAUDE.md", ".cursorrules",
                "SCOPE.md", "GLOSSARY.md", "CODING_STANDARDS.md", "LICENSES.md",
                "PROJECT_SPEC_AND_INDEXING_GUIDE.md", "run_goal.py"
            ]
            for ef in root_engine_files:
                src_f = os.path.join(PROJECT_ROOT, ef)
                dst_f = os.path.join(self.target_dir, ef)
                if os.path.exists(src_f) and not os.path.exists(dst_f):
                    shutil.copy2(src_f, dst_f)
                    created_files.append(ef)

        # 6. 生成多 Agent 兼容引导层 (适配 Codex, DeepSeek, Claude Code, Cursor 等)
        # 6.1 README.md
        readme_path = os.path.join(self.target_dir, "README.md")
        if not os.path.exists(readme_path):
            with open(readme_path, "w", encoding="utf-8") as f:
                f.write(f"""# {self.project_name} - AI Agent 协同工程项目

> 本项目基于 Antigravity 确定性 Agent 架构搭建，采用「单线贯通 · 规范索引驱动 · 机器断言验收」机制。
> 支持 Antigravity, Codex, DeepSeek (DSH/Cursor/Aider), Claude Code 等多 Agent 无缝协作。

## 🤖 AI Agent 入职与执行指令（初次接手必须阅读）
当你被分配到本项目开展任何分析或编码时，请严格按以下步骤入职：
1. **阅读纪律入口**：阅读根目录下的 `AGENT.md`（执行顺序与红线）与 `SPEC.md`；
2. **检索专有规范**：查阅 `references/INDEX.yaml`，或运行 `python tools/dev/reference_cli.py find-for-task --task "..."` 找到本项目独有的业务规则；
3. **查阅任务需求**：阅读 `spec.md`（规格与票据模板）与 `TODO.md`；
4. **台账纪律**：大方向变更先登记 `ledger/milestones/`，小任务先登记 `ledger/tasks/`，未登记不许开工；
5. **编码与审查**：动工前约定测试缝与红色验收命令；交付前完整读 `CODING_STANDARDS.md`，按 Standards / Spec 双轴出报告；
6. **长程自主推进**：运行 `python run_goal.py` 自动编译 DAG 并打勾推进。
""")
            created_files.append("README.md")

        # 6.2 AGENTS.md (Codex / OpenAI 标准适配)
        agents_md_path = os.path.join(self.target_dir, "AGENTS.md")
        if not os.path.exists(agents_md_path):
            with open(agents_md_path, "w", encoding="utf-8") as f:
                f.write("""# Universal Agent Discipline & Boundaries (Codex / Standard Agent)

> 本文件是本项目通用的 Agent 行为治理入口，只放导航指针，细则去对应文件读。

1. **核心宪法**: 详见 [AGENT.md](./AGENT.md) 与 [SPEC.md](./SPEC.md)，业务规格见 [spec.md](./spec.md)；
2. **编码标准**: 实现时按需查 [CODING_STANDARDS.md](./CODING_STANDARDS.md)，交付前的审查阶段必须完整读一遍，并按 Standards / Spec 双轴分别出报告；
3. **专有规范与索引**: 所有业务规范登记在 [references/INDEX.yaml](./references/INDEX.yaml) 中，严禁盲目猜写；
4. **物理隔离**: 业务代码只允许写入 `workspace/runs/<PLAN_ID>/01_work/`，严禁污染 `01_收件箱_放客户文件` 或根目录；
5. **机器命令断言**: 推进任务前必须执行验收命令（Exit code 0 准入）；
6. **台账纪律**: 大方向变更登记 `ledger/milestones/`，小任务登记 `ledger/tasks/`，统一使用 `python tools/dev/ledger_cli.py`。
""")
            created_files.append("AGENTS.md")

        # 6.3 CLAUDE.md (Claude Code 标准适配)
        claude_md_path = os.path.join(self.target_dir, "CLAUDE.md")
        if not os.path.exists(claude_md_path):
            with open(claude_md_path, "w", encoding="utf-8") as f:
                f.write("""# Claude Code Project Guidelines

Rules live in `AGENT.md`. Read it first; this file only points at what matters per phase.
- Before implementing: `python tools/dev/reference_cli.py find-for-task --task "<current_task>"`, align vocabulary with `GLOSSARY.md`.
- Before writing code: agree the seams under test and one acceptance command that currently fails.
- While implementing: work strictly inside `workspace/runs/<PLAN_ID>/01_work/`, keep diffs minimal.
- Before delivering: read `CODING_STANDARDS.md` in full, report Standards and Spec as two separate axes with evidence and rollback risk.
- Acceptance: `python -m pytest tests/unit` must exit 0 before marking items completed in `TODO.md`.
""")
            created_files.append("CLAUDE.md")

        # 6.4 .cursorrules (Cursor / Windsurf / DeepSeek-in-Cursor 适配)
        cursor_rules_path = os.path.join(self.target_dir, ".cursorrules")
        if not os.path.exists(cursor_rules_path):
            with open(cursor_rules_path, "w", encoding="utf-8") as f:
                f.write("""# Cursor & DeepSeek Rules for Index-Driven Architecture
- You are operating in an index-driven governance repository.
- Always read `AGENT.md` and check `references/INDEX.yaml` before implementing features.
- All code implementations must be quarantined in `workspace/runs/<PLAN_ID>/01_work/`.
- Never write temporary scripts or files to project root or `workspace/01_收件箱_放客户文件`.
- Always verify with `python tools/dev/reference_cli.py validate` and test runner.
""")
            created_files.append(".cursorrules")

        logger.info(f"标准工作区骨架打桩成功！共创建 {len(created_dirs)} 个目录，{len(created_files)} 个核心骨架文件。")
        return {
            "status": "success",
            "target_dir": self.target_dir,
            "project_name": self.project_name,
            "plan_id": self.plan_id,
            "standalone": self.standalone,
            "created_dirs_count": len(created_dirs),
            "created_files_count": len(created_files),
            "created_files": created_files
        }


def main():
    parser = argparse.ArgumentParser(description="一键工作区脚手架初始化中枢")
    parser.add_argument("--target", "-t", required=True, help="目标项目目录绝对或相对路径")
    parser.add_argument("--name", "-n", default="New_Project", help="新项目名称 (如 My_Fin_Analysis)")
    parser.add_argument("--type", default="general", help="业务类型 (如 general, devops, data)")
    parser.add_argument("--standalone", "-s", action="store_true", help="是否独立完整打包引擎代码 (包含核心调度器与宪法)")

    args = parser.parse_args()
    scaffolder = WorkspaceScaffolder(target_dir=args.target, project_name=args.name, pipeline_type=args.type, standalone=args.standalone)
    res = scaffolder.scaffold()
    print(f"\n🎉 恭喜！新项目 [{args.name}] 四象限工作区与索引中枢已成功创建在: {res['target_dir']}")
    print(f"👉 核心真源已就绪: TODO.md, spec.md, references/INDEX.yaml")
    print(f"👉 专有规范已就绪: references/docs/{scaffolder.project_slug}_rules.md")
    if args.standalone:
        print("👉 独立引擎代码已就绪: core/, schemas/, hooks/, tools/dev/, run_goal.py, AGENT.md")


if __name__ == "__main__":
    main()
