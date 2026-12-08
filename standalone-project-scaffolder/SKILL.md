---
name: standalone-project-scaffolder
description: 独立项目工程化脚手架与索引驱动规范管理技能。用于一键初始化搭建完全自给自足的新项目工程仓库（方案A，支持 minimal/standard/full 三档模式与 L0/L1/L2 风险分级），集成四象限业务沙箱、确定性调度引擎（core/schemas/hooks）、治理宪法（AGENT.md/spec.md/TODO.md）、判断性编码标准（CODING_STANDARDS.md）、规范索引中枢（references/INDEX.yaml）、两级验收标准台账（ledger/milestones 大方向台账 + ledger/tasks 小任务台账）与全套单测。内置官方使用教程（USAGE_TUTORIAL.md）与 AI Agent 全生命周期 8 套配套提示词（prompt_suite.md），覆盖规格六段模板、垂直切片拆票、测试缝与红色命令、双轴审查、台账登记与机器验收全套操作指引。内置 doctor 漂移体检与审计型宿主钩子开关。当用户需要新建项目、以标准工程结构打桩、挂载专有规范、登记验收台账、或让 AI 按照规范索引接手开发时使用本技能。
version: 1.3.0
---

# 独立项目工程化脚手架与索引驱动规范管理 (standalone-project-scaffolder)

本技能提供从「一键生成独立项目仓库」到「专有规范注册与索引寻路」，再到「AI Agent 零幻觉接手开发」的完整工程化闭环。

---

## 一、核心设计哲学与能力矩阵

1. **完全自给自足（方案 A）**：每个新项目都是一个解耦的独立工程仓库，内置完整的确定性调度引擎、质量守卫钩子、治理宪法与全套自检单测，无需依赖母工程路径。
2. **索引驱动寻路（Index-Driven Navigation）**：平台公共调度引擎与业务专有规范严格分离。所有业务计算规则、公式、容错红线归位于 `references/docs/`，并在 `references/INDEX.yaml` 登记。
3. **最小上下文对齐（Minimal Context Alignment）**：AI Agent 拒绝全量文本灌入，按图索骥仅挂载与当前步骤直接相关的规范，杜绝注意力稀释与幻觉。
4. **机器命令严苛断言（Exit Code 0 Verification）**：拒绝纯口头宣称完成，所有产出必须通过 `spec.md` 绑定的机器命令验证方可推进。
5. **判断性标准分层（Judgement vs Mechanical）**：机械规则一律落在 lint、单测与扫描器；`CODING_STANDARDS.md` 只收机器判不了的判断性规则（命名是否诚实、抽象是否过度、跨文件一致性），审查阶段才读，避免实现阶段背两套清单。
6. **规格先行、票据驱动（Spec → Tickets → Vertical Slices）**：需求先写成只含决策的规格（问题、方案、用户故事、实施决策、测试决策、范围外），再拆成带阻塞边的垂直切片票据，从「前沿」取票，禁止按层横向切开工。

---

## 二、工作流操作步骤

### 步骤 0：先给任务定级（L0 / L1 / L2）

任何改动开工前先按 `resources/RISK_TIERS.md` 定级，定级决定走哪条流程：

| 等级 | 判据 | 流程 |
|---|---|---|
| **L0** | 可逆小事：文案、注释、格式、单文件内局部改动 | 直接做，不入账、不走三问 |
| **L1** | 改接口、改配置、加依赖、新增功能 | 入账 + 三问 + 红命令 + 双轴审查 |
| **L2** | 删数据、覆盖交付件、批量迁移、改 core/hooks、外发 | L1 全部 + 备份 + 副本恢复验证 + 回滚方案 + 明确确认 |

定级拿不准时按高一级处理。打桩时该文件会自动写入项目根目录 `RISK_TIERS.md`。

---

### 步骤 1：一键打桩生成全新独立项目仓库

使用内置脚手架脚本在目标路径生成自给自足的独立工程：

```bash
# minimal：一次性脚本/分析（无引擎、无台账、无单测）
python scripts/scaffold_project.py --target "目标路径" --name "项目英文名" --mode minimal

# standard：长期维护项目（默认，引擎 + 单测 + 台账）
python scripts/scaffold_project.py --target "目标路径" --name "项目英文名" --mode standard

# full：客户交付/团队协作（全量，含 .agents 技能包）
python scripts/scaffold_project.py --target "目标路径" --name "项目英文名" --mode full

# 先看计划不落盘
python scripts/scaffold_project.py --target "目标路径" --name "项目英文名" --mode standard --dry-run
```

**模式选择判据**：交付后不再维护 → minimal；长期迭代的内部项目 → standard；客户交付或多人协作 → full。目标目录非空时脚本会拒绝执行，确认要裁剪再加 `--force`。

打桩完成后，目标工程已自带以下就绪结构：
* `core/`, `schemas/`, `hooks/`, `governance/`, `tools/dev/`：确定性调度引擎与质量审查工具；
* `tests/`：引擎单测（standard/full 模式）。与母工程内容耦合的用例（`CONSTITUTION.md` 三原则、示例路由、母工程索引与知识台账）在缺少对应资产时自动跳过，新工程应保持全绿；
* `spec.md`：本项目专属业务需求契约（含规格六段模板与票据切片规则）；
* `CODING_STANDARDS.md`：判断性编码标准（坏味道清单、测试反模式、双轴审查格式、交付证据要求），审查阶段必读；
* `TODO.md`：本项目单线推进主清单；
* `references/INDEX.yaml`：本项目规范注册与索引总表；
* `references/docs/<项目名>_rules.md`：本项目专有业务规约初始模板；
* `workspace/01_收件箱_放客户文件`：只读原始输入沙箱；
* `workspace/runs/<PLAN_ID>/`：三态动态隔离工作区 (`00_input`, `01_work`, `02_output`)；
* `workspace/02_发件箱_给客户成品`：客户交付成品区；
* `ledger/milestones/`：大方向与里程碑台账（框架级变更、方向调整，只增不改）；
* `ledger/tasks/`：小任务与细节优化台账（功能新增、缺陷修复，绑定验收命令）；
* `README.md`：内置 AI Agent 入职令与工程说明；
* `.scaffold_manifest.json`：框架托管文件的 SHA-256 清单，供 `doctor.py` 做只读漂移检测；
* `.gitattributes`：统一 LF 换行，避免 Windows 下 CRLF 噪音。

---

### 步骤 1.5：框架体检与宿主接线（v1.3.0 新增）

打桩后先体检，再按需接入宿主审计：

```bash
# 只读漂移检测：对比打桩清单，默认只提示不覆盖，退出码 0
python tools/dev/doctor.py
python tools/dev/doctor.py --json          # 机器可读
python tools/dev/doctor.py --strict        # 有漂移时退出码 1，供 CI 使用

# 审计型 Claude Code 钩子：恒返回 0，只记录不阻断；重复执行不会重复写入
python tools/dev/enable_hooks.py --mode audit --dry-run
python tools/dev/enable_hooks.py --mode audit
python tools/dev/enable_hooks.py --mode off
```

纪律：强阻断留给 `pytest` 与 CI，宿主钩子默认只审计。跨 Windows/Linux 的 shell 差异会让阻断型钩子误杀并卡死 Agent，不要默认开启。

---

### 步骤 2：撰写项目专有业务规范并注册到索引库

当项目有特殊的算法、税率公式、数据清洗规则或文件命名红线时：

1. **撰写规约文件**：在 `references/docs/` 下创建 Markdown 文件（如 `references/docs/custom_rules.md`）。
2. **注册进索引表**：使用 CLI 工具强断言注册：
   ```bash
   python tools/dev/reference_cli.py register \
     --id "ref-doc-custom-rules" \
     --category "doc" \
     --path "references/docs/custom_rules.md" \
     --title "业务专有计算规范" \
     --desc "规定数据清洗、算法精度与异常处理策略" \
     --tags "business" "rules" "calc"
   ```
   > 注册命令具备物理存在性强断言：若文件在磁盘上不存在，注册将立即被拒绝。

---

### 步骤 3：验收标准台账登记（大方向与小任务分流）

项目所有变更必须先入账再开工，台账分两级：

1. **大方向台账**（`ledger/milestones/entries.jsonl`）：框架级调整、里程碑达成、整体方向变更，追加记录且不覆盖历史：
   ```bash
   python tools/dev/ledger_cli.py add-milestone \
     --title "迁移到新调度引擎" \
     --reason "旧引擎无法断点续跑" \
     --acceptance "pytest tests/unit" \
     --scope "core/" \
     --impact "框架级"
   ```
2. **小任务台账**（`ledger/tasks/entries.jsonl`）：小功能、细节优化、缺陷修复：
   ```bash
   python tools/dev/ledger_cli.py add-task \
     --title "优化报表渲染速度" \
     --reason "渲染超 30 秒" \
     --acceptance "pytest tests/unit/test_report.py" \
     --scope "tools/reporting/"
   ```
3. **验证回写**：验收命令 Exit code 0 后，记录状态由 `registered` 自动流转为 `verified`；失败则标记 `rejected` 并保留验证日志：
   ```bash
   python tools/dev/ledger_cli.py verify --id T-20261115-001
   ```

台账纪律：缺少 `--acceptance` 的登记会被 CLI 拒绝（`validate` 子命令可全量核验）；未入账的变更视为违规开工。

---

### 步骤 4：AI Agent 标准入职与自主寻路

在 IDE 中打开新项目后，将以下标准指令输入给 AI 对话框（或从 `resources/onboarding_prompt.md` 读取）：

```markdown
你好，你现在接手了本项目。本项目已基于确定性工程治理框架搭建。
请严格按以下步骤阅读项目上下文并建立认知，严禁未读规范直接修改代码：

1. 阅读根目录的 AGENT.md，明确执行顺序、物理沙箱区与禁止修改区；
2. 查阅 references/INDEX.yaml，了解本项目已登记的所有规范与参考资料；
3. 读取 spec.md（规格与票据模板）和 TODO.md，明确当前业务需求与推进目标；
4. 当需要编写具体业务逻辑时，使用 python tools/dev/reference_cli.py find-for-task --task "你的子任务" 顺着索引查阅专属业务规则；
5. 在动手写代码前，向我提出三问对齐：输入与假设、受影响的接口与测试缝、一条当前会红的验收命令，经确认后再进行沙箱编写；
6. 交付前完整读一遍 CODING_STANDARDS.md，按 Standards / Spec 双轴分别出审查报告。

请确认你已读取上述文件，并向我简要汇报你识别到的项目现状与第一步行动。
```

---

### 步骤 5：规范寻路与 VibeCoding 质量守卫

AI 在新项目中进行具体编码操作时，必须严格执行：
1. **任务定向寻路**：
   ```bash
   python tools/dev/reference_cli.py find-for-task --task "当前子任务描述"
   ```
   系统自动比对 `references/INDEX.yaml`，返回强匹配的规范路径并精准加载。
2. **三问澄清**：输入与假设、受影响的接口与测试缝、一条当前确实会红的验收命令。
3. **红绿循环**：一次一个测试、一份最小实现，逐片推进；不先铺一排测试再写实现。
4. **沙箱物理隔离开发**：严禁在只读收件箱或项目根目录写临时文件，必须在 `workspace/runs/<PLAN_ID>/01_work` 中操作。
5. **机器命令转绿断言**：执行绑定的验收命令，单测通过后在 `TODO.md` 打勾。

---

### 步骤 6：交付前双轴审查与证据归档

交付前两步，缺一步不许收工：

1. **双轴审查**（参考 `CODING_STANDARDS.md` §8）：
   - Standards 轴：对照 `CODING_STANDARDS.md` 与项目文档化规约扫 diff，区分硬违规与坏味道提示；
   - Spec 轴：对照规格/票据检查缺项、实现错误与范围外增量；
   - 两轴分列出报告，禁止合并排序。
2. **证据归档**（参考 `CODING_STANDARDS.md` §9）：交付说明包含验证命令原文、改动前后输出、回滚风险（单向门/双向门）与爆炸半径；`auto_reviewer.py` 与 `pytest tests/unit` 必须全绿。

---

## 三、常用工具命令速查表

| 操作意图 | 执行命令 |
|---|---|
| 打桩生成新独立项目（三档） | `python scripts/scaffold_project.py --target "路径" --name "名称" --mode minimal\|standard\|full` |
| 预览打桩计划（不落盘） | `python scripts/scaffold_project.py --target "路径" --name "名称" --mode standard --dry-run` |
| 查看新项目所有已登记规范 | `python tools/dev/reference_cli.py list` |
| 按分类过滤查看规范 | `python tools/dev/reference_cli.py list --category doc` |
| 按关键词检索规范 | `python tools/dev/reference_cli.py search --keyword 关键词` |
| 根据当前任务推荐适用规范 | `python tools/dev/reference_cli.py find-for-task --task "任务描述"` |
| 全量核验索引物理有效性 | `python tools/dev/reference_cli.py validate` |
| 登记大方向/里程碑台账 | `python tools/dev/ledger_cli.py add-milestone --title "..." --reason "..." --acceptance "..." --impact "框架级"` |
| 登记小任务/细节优化台账 | `python tools/dev/ledger_cli.py add-task --title "..." --reason "..." --acceptance "..."` |
| 执行台账验收并回写状态 | `python tools/dev/ledger_cli.py verify --id T-20261115-001` |
| 查看两级台账 | `python tools/dev/ledger_cli.py list --type milestone` 或 `--type task` |
| 校验台账完整性 | `python tools/dev/ledger_cli.py validate` |
| 运行全量自检单元测试 | `pytest tests/unit` |
| 框架漂移体检（只读） | `python tools/dev/doctor.py`（`--strict` 供 CI） |
| 接入/移除审计钩子 | `python tools/dev/enable_hooks.py --mode audit\|off` |

---

## 四、使用教程与配套资源 (Tutorial & Resources)

本技能在 `resources/` 目录中集成了开箱即用的完整实操教程与提示词套件：

* **官方完整使用教程 ([USAGE_TUTORIAL.md](resources/USAGE_TUTORIAL.md))**：包含全平台安装（Antigravity、Cursor、Claude Code、Codex）、四象限目录原理、7 阶段生命周期深度拆解、CLI 速查与疑难排查（FAQ）；
* **AI Agent 全生命周期配套提示词套件 ([prompt_suite.md](resources/prompt_suite.md))**：包含入职令、规格六段模板、垂直切片拆票、三问澄清与测试缝、索引寻路、沙箱隔离、代码实现、双轴审查与机器验收、踩坑沉淀共 8 套专业标准化提示词；
* **入职令快速模板 ([onboarding_prompt.md](resources/onboarding_prompt.md))**：新项目启动时一键粘贴给 AI 的引导指令；
* **专有业务规约模板 ([project_rule_template.md](resources/project_rule_template.md))**：用于快速撰写新项目专有规则的 Markdown 模板；
* **任务风险分级 ([RISK_TIERS.md](resources/RISK_TIERS.md))**：L0/L1/L2 判定顺序与各等级动作，打桩时复制到项目根目录；
* **打桩执行脚本 ([scaffold_project.py](scripts/scaffold_project.py))**：支持跨目录与自定义引擎底座的一键打桩脚本。
