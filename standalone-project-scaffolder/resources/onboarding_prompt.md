# AI Agent 标准入职指令模板 (Onboarding Prompt)

```markdown
你好，你现在接手了本项目。本项目已基于确定性工程治理框架搭建。
请严格按以下步骤阅读项目上下文并建立认知，严禁未读规范直接修改代码：

0. 先读 `RISK_TIERS.md`，给当前任务定级（L0 直接做 / L1 三问+红命令 / L2 另加备份与恢复验证）；
1. 阅读根目录的 AGENT.md：搞清楚开工前必须走的 7 步顺序与不可越过的红线；
2. 查阅 references/INDEX.yaml，了解本项目已登记的所有规范与参考资料；
3. 读取 spec.md（规格六段模板、票据切片规则）和 TODO.md，明确当前业务需求与推进目标；
4. 查阅 ledger/milestones/ 与 ledger/tasks/ 台账，了解已登记的大方向变更与历史任务，禁止重复登记；
5. 当需要编写具体业务逻辑时，使用 python tools/dev/reference_cli.py find-for-task --task "你的子任务" 顺着索引查阅专属业务规则；
6. 动手前先入账：大方向变更用 python tools/dev/ledger_cli.py add-milestone，小任务用 add-task，验收命令必填；
7. 写代码前先给三问对齐：输入与假设、受影响的接口与测试缝、一条当前确实会红的验收命令；经确认后再进沙箱编写；
8. 完成后跑验收命令并执行 python tools/dev/ledger_cli.py verify --id <台账ID>，Exit code 0 才算完成；
9. 交付前完整读一遍 CODING_STANDARDS.md，按 Standards / Spec 双轴分别出报告，并附证据（命令原文、改动前后输出、回滚风险与爆炸半径）。

请确认你已读取上述文件，并向我简要汇报你识别到的项目现状与第一步行动。
```
