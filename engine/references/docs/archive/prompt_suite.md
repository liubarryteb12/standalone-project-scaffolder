# 【工业级实战全景】AI Agent 确定性工程治理配套提示词全集 (PROMPT_SUITE.md)

> **设计哲学**：单线贯通 · 规范索引寻路 · 物理沙箱隔离 · 机器退出码 0 断言  
> **适用平台**：Antigravity · OpenAI Codex · DeepSeek (Web/Cursor/Aider) · Claude Code · Windsurf  
> **使用说明**：本文件收录从立项打桩、AI 入职、规范注册、VibeCoding 三问对齐到沙箱编码与六维审查的全生命周期标准化提示词，复制即用。

---

## 目录索引
1. [Prompt 1：新项目 AI Agent 冷启动入职令（通用多 Agent 版）](#prompt-1新项目-ai-agent-冷启动入职令通用多-agent-版)
2. [Prompt 2：使用方案 A 一键生成自给自足独立项目打桩指令](#prompt-2使用方案-a-一键生成自给自足独立项目打桩指令)
3. [Prompt 3：新项目专有业务规约提炼与索引挂载指令](#prompt-3新项目专有业务规约提炼与索引挂载指令)
4. [Prompt 4：VibeCoding 编码前“三问澄清与机器断言”对齐令](#prompt-4vibecoding-编码前三问澄清与机器断言对齐令)
5. [Prompt 5：单线任务沙箱隔离执行与防污染守则令](#prompt-5单线任务沙箱隔离执行与防污染守则令)
6. [Prompt 6：任务完成与自动化六维代码走查验收令](#prompt-6任务完成与自动化六维代码走查验收令)
7. [Prompt 7：多平台外挂专属适配提示词片段（Codex / DeepSeek / Claude Code）](#prompt-7多平台外挂专属适配提示词片段)

---

## Prompt 1：新项目 AI Agent 冷启动入职令（通用多 Agent 版）
> **适用场景**：你刚刚用 IDE（Antigravity、Cursor、VSCode、Windsurf）打开了一个新建好的项目，第一次向 AI 对话框打招呼时发送。此指令用于一次性建立 AI 的敬畏心与规则意识，彻底杜绝“未读规范直接盲写乱改”。

```markdown
你好！你现在接管了本项目。本项目已严格接入「确定性工程治理与规范索引驱动体系」。
在开展任何具体的业务分析、设计或编写代码之前，你必须按以下法定顺序建立认知：

1. 【阅读第一宪法】：阅读项目根目录的 AGENT.md 与 SPEC.md，明确你的行为准则、只读受限区域与物理沙箱红线；
2. 【检索专有规范】：查阅 references/INDEX.yaml，了解本项目已登记的所有专属业务规约、通用模块与代码范例；
3. 【明确当前目标】：阅读 spec.md 和 TODO.md，明确本项目当前要实现的核心目标与单线推进进度条；
4. 【任务寻路铁律】：在执行具体子任务时，严禁凭空猜测逻辑，必须使用命令检索专属规则：
   python tools/dev/reference_cli.py find-for-task --task "你的子任务描述"
5. 【三问澄清前置】：严禁直接开始写代码！你必须向我发起 VibeCoding 三问对齐（输入是什么、产物落盘路径、机器用什么命令验证退出码为 0），经我确认后方可动工。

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

## Prompt 4：VibeCoding 编码前“三问澄清与机器断言”对齐令
> **适用场景**：准备让 AI 动手写代码或实现某个具体功能之前。本提示词强迫 AI 必须交出“机器断言命令”，绝不接受任何“做好了/已完成”的口头宣称。

```markdown
我们即将推进 TODO.md 中的子任务：[例如：实现银行流水解析与脏数据清洗]。

在动工修改任何代码之前，根据 VibeCoding 质量守卫与 stop-wishing-spec 铁律，你必须向我正式提交一份【三问澄清记录 (Clarification Record)】供我确认：

1. 【输入假设 (Input Assumptions)】：
   - 本步骤依赖的上游输入文件具体路径是什么？
   - 输入数据的数据结构、字段格式、编码是什么？对空值与异常格式的容忍度是什么？
2. 【物理边界与影响面 (Boundary Impact)】：
   - 本次改动仅允许在沙箱哪个目录下写文件？（必须为 workspace/runs/[PLAN_ID]/01_work/）
   - 是否承诺绝对不修改 workspace/01_收件箱_放客户文件 与工程根目录？
3. 【机器验收命令 (Acceptance Command - 最核心铁律)】：
   - 本次任务完成后，底层操作系统使用什么确定性命令来进行机器验证（Exit code 0 准入）？
   - 严禁空泛或口头验收！请给出具体的 bash / python 命令（如：python -m pytest tests/test_parser.py 或 python -c "import os; assert os.path.getsize(...) > 0"）。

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

请开始在沙箱中编写代码并就地运行验证。
```

---

## Prompt 6：任务完成与自动化六维代码走查验收令
> **适用场景**：AI 声称代码已编写完成，要求其执行机器退出码自测、运行自动代码审查器，并完成 TODO.md 的状态流转。

```markdown
请停止编写代码，正式进入【六维审查与机器断言验收流程】：

1. 【执行机器验收断言】：
   运行三问澄清中承诺的验收命令：[例如：python -m pytest tests/test_parser.py]。
   向我出示终端真实的运行输出与退出码（必须为 Exit code 0）；
2. 【运行自动化六维代码审查器】：
   运行审查工具分析本次改动：
   python tools/dev/auto_reviewer.py
   出示 AST 语法分析、写死硬编码检查、最小改动阈值判决（PASS / WARN / BLOCKED）；
3. 【全量单元测试防退化校验】：
   运行 pytest tests/unit 确保全工程基础功能未发生退化；
4. 【推进单线进度清单】：
   仅在上述三项全部绿灯通过的前提下，在 TODO.md 中将当前任务由 [ ] 更新为 [x]，并更新完成度百分比；
5. 【生成阶段汇报】：
   简要汇报产物落盘路径、耗时与生成的交付结果。
```

---

## Prompt 7：多平台外挂专属适配提示词片段

### 7.1 给 OpenAI Codex 的专属前置引导
> Codex 偏好紧凑的契约式指令。在对话开始时发送：
```markdown
You are operating in an index-driven engineering project.
Always follow the constraints in AGENTS.md and SPEC.md.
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
When implementing features, write tests first, run pytest tests/unit, and assert exit code 0 before updating TODO.md.
```
