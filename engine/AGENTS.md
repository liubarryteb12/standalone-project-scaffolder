# Universal Agent Discipline & Boundaries (Codex / Standard Agent)

> 本文件是所有 Agent（Codex、DeepSeek、Claude Code、Antigravity）的通用入口，**只放导航指针，不放细则**。细则一律去对应文件读，避免同一规则两处维护、两处漂移。

1. **治理入口**: [AGENT.md](./AGENT.md)（执行顺序与红线）、[governance/CONSTITUTION.md](./governance/CONSTITUTION.md)（架构宪法）、[spec.md](./spec.md)（需求规格与规格/票据模板）；
2. **编码标准**: 实现时按需查 [CODING_STANDARDS.md](./CODING_STANDARDS.md)，**交付前的审查阶段必须完整读一遍**，并按 Standards / Spec 双轴分别出报告；
3. **术语与边界**: [GLOSSARY.md](./GLOSSARY.md) 对齐术语，[SCOPE.md](./SCOPE.md) 确认范围；
4. **专有规范与索引**: 所有业务规范登记在 [references/INDEX.yaml](./references/INDEX.yaml)，严禁盲目猜写；技能寻路用 `python tools/dev/skill_cli.py find-for-task --task "..."`；
5. **物理隔离**: 业务代码只允许写入 `workspace/runs/<PLAN_ID>/01_work/`，严禁污染 `workspace/01_收件箱_放客户文件` 或根目录；
6. **机器命令断言**: 推进任务前必须执行 spec.md §4 的四件套验收命令（Exit code 0 准入）：`python -m pytest tests/unit`、`python tools/dev/reference_cli.py validate`、`python tools/dev/ledger_cli.py validate`、`python tools/dev/skill_cli.py validate`。
