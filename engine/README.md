# Claude_Base - 通用工程基座

> 本项目基于确定性 Agent 架构搭建，采用「单线贯通 · 规范索引驱动 · 机器断言验收」机制。
> 定位为通用工程基座，作为后续各类工程任务的规范化底座，当前未绑定具体业务。
> 支持 Claude Code, Codex, DeepSeek (DSH/Cursor/Aider), Cursor 等多 Agent 无缝协作。

## 基座能力
- 四象限物理沙箱：收件箱只读，runs 三态隔离，发件箱封箱交付；
- 确定性调度引擎：core/ 与 hooks/ 提供状态机、检查点、质量守卫与边界拦截；
- 索引驱动规约：references/INDEX.yaml 统一管理规约，AI 按需寻路，最小上下文对齐；
- 两级验收台账：ledger/milestones 记大方向，ledger/tasks 记小任务，验收命令 Exit code 0 准入。
- 项目级技能体系：skills/ 为随框架走的精简核心技能，project_skills/ 为随项目走的项目专属技能，同名时项目级覆盖全局级，通过 skill_cli 统一检索并纳入索引。

## 项目级技能体系
技能分两层，全局精简核心，项目按需适配。全局层 skills/ 只放跨项目通用的稳定技能，项目层 project_skills/ 承载各项目专属 SOP，随项目仓库交付。查找技能用 `python tools/dev/skill_cli.py find-for-task --task "..."`，校验用 `python tools/dev/skill_cli.py validate`，新增技能后用 `python tools/dev/skill_cli.py sync-index` 写入 project_skills/INDEX.yaml。详见 references/docs/project_skills_architecture.md。

## AI Agent 入职与执行指令（初次接手必须阅读）
第一天必读顺序：README(本文件) -> AGENT.md -> spec.md -> GLOSSARY.md -> project_skills/SKILL_INDEX.md；按需再读：SCOPE.md、PROJECT_SPEC_AND_INDEXING_GUIDE.md、references/docs/ 下规约。

1. 建立技能全景：会话开始先运行 `python tools/dev/skill_cli.py overview`，或直接读 project_skills/SKILL_INDEX.md，禁止逐个打开全部 skill.yaml 与 prompt.md；
2. 检索专有规范：查阅 references/INDEX.yaml，或运行 `python tools/dev/reference_cli.py find-for-task --task "..."` 与 `python tools/dev/skill_cli.py find-for-task --task "..."`。若 find-for-task 返回空结果，属正常现象（基座未绑定业务），先通读 platform_base_rules.md 再按需注册新规约；
3. 查阅基座目标：阅读 spec.md 与 TODO.md，开工前按 AGENT.md 的 7 步寻路执行；
4. 台账纪律：大方向变更先登记 ledger/milestones/，小任务先登记 ledger/tasks/，未登记不许开工；
5. 机器断言：任何完成声明必须附带真实运行的验收命令输出（Exit code 0）。

## 基座自检
```bash
python -m pytest tests/unit
python tools/dev/reference_cli.py validate
python tools/dev/ledger_cli.py validate
python tools/dev/skill_cli.py validate
```
