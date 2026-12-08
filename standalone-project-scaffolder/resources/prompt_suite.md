# 【工业级实战全景】AI Agent 确定性工程治理配套提示词全集 (PROMPT_SUITE.md)

> **设计哲学**：单线贯通 · 规范索引寻路 · 物理沙箱隔离 · 机器退出码 0 断言  
> **适用平台**：Antigravity · OpenAI Codex · DeepSeek (Web/Cursor/Aider) · Claude Code · Windsurf  
> **使用说明**：本文件收录从立项打桩、AI 入职、规格编写、拆票、VibeCoding 三问对齐、沙箱编码、双轴审查到机器验收的全生命周期标准化提示词，复制即用。

---

## 目录索引
1. [Prompt 1：新项目 AI Agent 冷启动入职令（通用多 Agent 版）](#prompt-1新项目-ai-agent-冷启动入职令通用多-agent-版)
2. [Prompt 2：使用方案 A 一键生成自给自足独立项目打桩指令](#prompt-2使用方案-a-一键生成自给自足独立项目打桩指令)
3. [Prompt 3：新项目专有业务规约提炼与索引挂载指令](#prompt-3新项目专有业务规约提炼与索引挂载指令)
4. [Prompt 4：VibeCoding 编码前“三问澄清与测试缝”对齐令](#prompt-4vibecoding-编码前三问澄清与测试缝对齐令)
5. [Prompt 5：单线任务沙箱隔离执行与防污染守则令](#prompt-5单线任务沙箱隔离执行与防污染守则令)
6. [Prompt 6：交付前双轴审查、证据与机器验收令](#prompt-6交付前双轴审查证据与机器验收令)
7. [Prompt 7：多平台外挂专属适配提示词片段（Codex / DeepSeek / Claude Code）](#prompt-7多平台外挂专属适配提示词片段)
8. [Prompt 8：规格六段 → 垂直切片拆票 → 前沿取票全链路令](#prompt-8规格六段--垂直切片拆票--前沿取票全链路令)

---

## Prompt 1：新项目 AI Agent 冷启动入职令（通用多 Agent 版）
> **适用场景**：你刚刚用 IDE（Antigravity、Cursor、VSCode、Windsurf）打开了一个新建好的项目，第一次向 AI 对话框打招呼时发送。此指令用于一次性建立 AI 的敬畏心与规则意识，彻底杜绝“未读规范直接盲写乱改”。

```markdown
你好！你现在接管了本项目。本项目已严格接入「确定性工程治理与规范索引驱动体系」。
在开展任何具体的业务分析、设计或编写代码之前，你必须按以下法定顺序建立认知：

1. 【阅读第一宪法】：阅读项目根目录的 AGENT.md 与 CONSTITUTION.md，明确你的行为准则、只读受限区域与物理沙箱红线；
2. 【检索专有规范】：查阅 references/INDEX.yaml，了解本项目已登记的所有专属业务规约、通用模块与代码范例；
3. 【明确当前目标】：阅读 spec.md 和 TODO.md，明确本项目当前要实现的核心目标与单线推进进度条；
4. 【任务寻路铁律】：在执行具体子任务时，严禁凭空猜测逻辑，必须使用命令检索专属规则：
   python tools/dev/reference_cli.py find-for-task --task "你的子任务描述"
5. 【三问澄清前置】：严禁直接开始写代码！你必须向我发起 VibeCoding 三问对齐（输入与假设、受影响的接口与测试缝、一条当前会红的验收命令），经我确认后方可动工；
6. 【交付前审查】：完整阅读 CODING_STANDARDS.md，按 Standards / Spec 双轴分别出报告。

请明确回复：“我已完整通读上述宪法与索引目录”，并向我汇报你识别到的：
- 本项目当前所处的阶段（TODO.md 第一项未打勾的任务是什么）；
- 本项目已登记的专有规范有哪些；
- 你的第一步具体行动计划。
```

---

## Prompt 2：使用方案 A 一键生成自给自足独立项目打桩指令
> **适用场景**：你需要新建一个业务项目（如财务对账、数据清洗、后端微服务），指示母工程 Agent 通过“方案 A”生成一个完全脱离当前工程、自带完整调度引擎与测试的独立新仓库。

```markdown
请帮我立项并初始化一个全新的工程项目（采用【方案 A：自给自足独立项目模式】）。

【新项目基本信息】
- 项目英文名称（PascalCase 或 snake_case）：[例如：Finance_Reconcile]
- 目标存放绝对路径：[例如：D:\Workspaces\Finance_Reconcile]
- 业务领域简述：[例如：实现每日银行流水与内部订单系统的对账与异常标记]

【执行要求】
1. 调用脚手架工具执行物理打桩，必须附加 --standalone 参数，以完整复印 core/、schemas/、hooks/、tools/dev/、tests/ 等核心引擎模块与单测；
2. 确保在目标目录自动生成 TODO.md、spec.md、references/INDEX.yaml、AGENTS.md、.cursorrules、CLAUDE.md 以及专属规则模板 references/docs/[项目名]_rules.md；
3. 打桩完成后，请在目标路径就地运行 pytest tests/unit，确保新工程具备独立 100% 绿灯自检能力，并向我汇报生成的目录结构与验证结果。
```

---

## Prompt 3：新项目专有业务规约提炼与索引挂载指令
> **适用场景**：你手头有一份具体的业务需求文档、业务公式、计算舍入标准或容错红线（例如税额计算法、去重规则、文件命名格式），要求 AI 规范化提炼并注册进索引总表。

```markdown
请基于我提供的以下业务规则说明，帮我提炼一份标准的项目专有业务规约，并使用 CLI 工具注册进 references/INDEX.yaml。

【原始业务规则内容】：
[在此粘贴你的具体业务规则，例如：
1. 涉及金额计算必须保留两位小数，采用银行家舍入法；
2. 订单流水必须按日期倒序排列，重复的 order_id 必须打入异常表，不可跳过；
3. 输出结果文件必须命名为 reconciled_YYYYMMDD.csv，UTF-8 编码，包含表头。]

【规约提炼与注册要求】：
1. 在 references/docs/ 目录下创建规约文件：[如 references/docs/reconciliation_rules.md]；
2. 必须包含三要素：业务核心定义与计算公式、交付物质量与格式红线、验收检验命令；
3. 编写完成后，运行终端命令将其注册到 references/INDEX.yaml（确保使用强类型元数据标签）：
   python tools/dev/reference_cli.py register --id "ref-doc-[规则标识]" --category "doc" --path "references/docs/[规则文件名].md" --title "[规约中文标题]" --desc "[简要描述]" --tags "[标签1]" "[标签2]"
4. 运行 python tools/dev/reference_cli.py validate 确保物理文件与索引双向有效，并打印注册详情。
```

---

## Prompt 4：VibeCoding 编码前“三问澄清与测试缝”对齐令
> **适用场景**：准备让 AI 动手写代码或实现某个具体功能之前。本提示词强迫 AI 交出测试缝与一条当前会红的命令，绝不接受任何“做好了/已完成”的口头宣称。

```markdown
我们即将推进 TODO.md 中的子任务：[例如：实现银行流水解析与脏数据清洗]。

在提交三问之前，先按 `RISK_TIERS.md` 给本任务定级：L0（可逆小事）直接说明并跳过三问；L2 需额外给出影响范围、备份方式与恢复验证步骤。

在动工修改任何代码之前，根据 VibeCoding 质量守卫与 stop_wishing 铁律，你必须向我正式提交一份【三问澄清记录 (Clarification Record)】供我确认：

1. 【输入与假设 (Input Assumptions)】：
   - 本步骤依赖的上游输入文件具体路径是什么？
   - 输入数据的数据结构、字段格式、编码是什么？对空值与异常格式的容忍度是什么？
2. 【影响与测试缝 (Boundary & Seam)】：
   - 本次改动影响哪些既有接口？测试写在哪一道公共缝上？优先复用既有缝、取最高层，不要为测试新造一堆缝；
   - 本次改动仅允许在沙箱哪个目录下写文件？（必须为 workspace/runs/[PLAN_ID]/01_work/）
3. 【红色验收命令 (Red Acceptance Command - 最核心铁律)】：
   - 哪一条命令现在就能跑、并且此刻确实是红的？请贴出命令与当前的失败输出；
   - 严禁空泛或口头验收！必须给出具体命令（如 python -m pytest tests/test_parser.py 或 python -c "import os; assert os.path.getsize(...) > 0"）。

请先向我输出上述三问对齐方案。在我回复“确认”之前，严禁直接生成业务代码！
```

---

## Prompt 5：单线任务沙箱隔离执行与防污染守则令
> **适用场景**：三问澄清已通过，正式批准 AI 编写业务逻辑脚本。本提示词勒紧沙箱边界与代码防污染红线。

```markdown
三问澄清方案已确认，批准动工。请严格在物理沙箱受控环境下实现功能：

【物理隔离红线】：
1. 你的业务脚本必须保存在 workspace/runs/[PLAN_ID]/01_work/ 下；
2. 中间过程临时文件只能写入 01_work/，最终交付结果写入 02_output/；
3. 严禁污染只读输入区（01_收件箱_放客户文件/ 或 00_input/），严禁直接向项目根目录倾倒任何 .csv、.png、.zip、.txt 临时文件，违者将被 BoundaryGuard 物理拦截熔断；
4. 遵循最小改动原则（Minimal Diff）：单步改动聚焦当前任务，单次修改不超过 200 行，严禁无故大面积重构不相关模块。

【实现纪律】：
- 按红绿循环逐片推进：一次一个测试、一份最小实现，不先铺一排测试；
- 测试只验证公共接口行为，期望值来自独立真源（手算样例、规约原文），不按实现方式重算；
- 只改与目标直接相关的语句，不顺手格式化、不重命名无关符号。

请开始在沙箱中编写代码并就地运行验证。
```

---

## Prompt 6：交付前双轴审查、证据与机器验收令
> **适用场景**：AI 声称代码已编写完成。要求它先跑确定性检查，再分别出 Standards / Spec 两轴报告，并附交付证据。

```markdown
请停止编写代码，正式进入【双轴审查与机器断言验收流程】：

1. 【确定性检查先行】：
   - 运行三问澄清中承诺的验收命令：[例如：python -m pytest tests/test_parser.py]，出示真实输出与退出码（必须为 Exit code 0）；
   - 运行 python tools/dev/auto_reviewer.py，出示 AST 语法、硬编码扫描与最小改动阈值判决（PASS / WARN / BLOCKED）；
   - 运行 pytest tests/unit 确保全工程未退化。
   机器已能判定的问题不再进入人工报告。

2. 【Standards 轴报告】（对照 CODING_STANDARDS.md 与项目文档化规约）：
   - 逐条扫 diff：正确性、安全性、性能、可维护性、测试覆盖、边界防御；
   - 逐条对照 12 类坏味道；
   - 区分硬违规（违反文档化标准）与判断性提示（坏味道）。

3. 【Spec 轴报告】（对照规格/票据）：
   - 规格要求但缺失或只实现一半的；实现方式错误的；规格没要求却做了的（范围外增量）；
   - 每条引用规格原文一句话。

4. 【输出规则】：两轴分列成节，禁止合并、禁止跨轴选出总冠军；每条附位置、依据与建议动作，单轴 400 字以内。

5. 【交付证据与风险】：附验证命令原文、改动前后输出对比、回滚风险（单向门/双向门）与爆炸半径。

6. 【推进单线进度清单】：仅在上述全部绿灯且发现已处理的前提下，将 TODO.md 当前任务由 [ ] 更新为 [x]。
```

---

## Prompt 7：多平台外挂专属适配提示词片段

### 7.1 给 OpenAI Codex 的专属前置引导
> Codex 偏好紧凑的契约式指令。在对话开始时发送：
```markdown
You are operating in an index-driven engineering project.
Always follow the constraints in AGENTS.md and CONSTITUTION.md.
Before writing code:
1. Query domain rules via: python tools/dev/reference_cli.py find-for-task --task "<task>"
2. Restrict all new scripts to: workspace/runs/<PLAN_ID>/01_work/
3. Provide an executable acceptance command (Exit code 0) for verification.
```

### 7.2 给 DeepSeek（网页端 / Cursor / Aider）的专属深度分析引导
> DeepSeek 推理能力强，注重逻辑因果与严密边界。发送此指令可最大化激发其架构审查潜能：
```markdown
请以严谨防御型架构师（Defensive Software Architect）的角色接入本项目。
本项目推崇“先对齐后编码、代码数据严格隔离、机器命令真实验证”。
请阅读项目中的 AGENT.md 与 references/INDEX.yaml。
在审查或编写代码时，请重点推演极端边界条件（如空文件、脏字段、大文件分片、网络抖动重试），并为你的实现配套设计退出码断言测试脚本。
```

### 7.3 给 Claude Code 的专属 CLI 命令引导
> Claude Code 拥有强大的 Bash 工具执行能力。发送此指令可让其直接调用 CLI 工具链：
```markdown
Please check CLAUDE.md first.
Always navigate the workspace references using:
python tools/dev/reference_cli.py list
Before writing code, agree the seams under test and one acceptance command that currently fails.
When delivering, read CODING_STANDARDS.md in full and report Standards and Spec as two separate review axes, with before/after evidence and rollback risk.
Run pytest tests/unit and assert exit code 0 before updating TODO.md.
```

---

## Prompt 8：规格六段 → 垂直切片拆票 → 前沿取票全链路令
> **适用场景**：需求还只是一段口头描述或一份业务文档，需要先定型再开工。本提示词让 AI 按规格模板落笔、拆成带阻塞边的垂直切片，再从前沿逐张执行。

```markdown
我们要把这个需求做成可执行的任务图，先不要写业务代码。按以下三步走：

【第一步：写规格（只写决策）】
按 spec.md §6 的六段结构输出：
1. 问题陈述（用户视角，现在遇到什么）；
2. 解决方案（用户视角，改完之后是什么样）；
3. 用户故事（尽可能长的编号列表：作为 <角色>，我想要 <能力>，以便 <收益>）；
4. 实施决策（要建或改的模块、受影响接口、Schema 变化、接口契约、关键交互）；
5. 测试决策（什么算好测试、哪些模块被测、同类测试先例、测试所在的缝）；
6. 范围外（本次明确不做的事）。
禁止写具体文件路径与代码片段（原型片段例外，需注明来源）。写完先给我确认。

【第二步：拆成垂直切片票据】
1. 每张票据穿过所有相关层，切成一条窄但完整的路径，可独立演示或验证；能在一个干净上下文窗口内做完；
2. 每张票据写明 Blocked by：哪些票据必须先完成，没有就写「无，可立即开工」；
3. 需要预重构的，预重构单独先成票；
4. 宽重构（波及全仓的机械改动）改用「扩展—迁移—收缩」分批成票，不得强行塞进一张票；
5. 每条验收标准 1:1 绑定一条机器可执行 verify_command（E11/E12），缺指令的票据不得进入执行；
6. 以编号列表把标题、阻塞边、交付的端到端行为、验收标准列给我，确认粒度和阻塞边后才发布。

【第三步：从前沿取票执行】
1. 永远从阻塞边已全部满足的「前沿」任取一张，不按编号顺序硬走；
2. 每张票开工前重复三问对齐（输入与假设、测试缝、当前会红的命令）；
3. 每张票完成后跑其绑定的 verify_command 与 pytest tests/unit，再交给我双轴审查；
4. 规格中途变更：生成新版本规格与新的 card_sha256，旧票据不私自改写。
```
