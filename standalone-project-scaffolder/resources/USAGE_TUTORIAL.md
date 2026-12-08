# standalone-project-scaffolder 技能官方使用教程与全平台实操手册

> **技能名称**: `standalone-project-scaffolder`  
> **定位**: 独立项目工程化脚手架与索引驱动规范管理技能  
> **适用平台**: Google Antigravity, Claude Code, Cursor, Windsurf, Codex, DeepSeek 客户端等所有支持 Agent 扩展的环境  
> **版本**: 1.0.7 (完全通用化框架基线)

---

## 一、技能核心定位与解决的痛点

在传统的 AI 辅助编程（Vibe Coding）与多 Agent 协作场景中，开发者常面临四大痛点：
1. **上下文爆炸与注意力稀释**：向 AI 塞入全量项目代码或冗长规范，导致核心规则被遗忘，出现严重幻觉；
2. **多项目依赖污染**：子项目直接引用公共库路径，导致项目迁移、交接或交付时无法独立运行；
3. **数据越界与无隔离破坏**：AI 随意篡改客户给的原始输入文件，或在根目录生成大量临时杂乱文件；
4. **口头宣称完成（幻觉欺骗）**：AI 声称代码已写好且测试通过，但实际运行报错，缺乏客观的机器验收机制。

`standalone-project-scaffolder` 通过以下三大确定性防线彻底解决上述问题：
* **四象限物理沙箱**：将输入、执行、产物、审计从物理目录层面严格隔离，原始数据绝对只读，草稿全数收敛；
* **索引驱动精准寻路**：公共框架调度与业务专有规范解耦，AI 按需定向检索规约，最小上下文对齐；
* **机器命令严苛断言**：一切以 Exit Code 0（退出码 0）为唯一准绳，杜绝虚假宣称。

---

## 二、安装与部署指引（全平台支持）

本技能支持全局安装（所有项目通用）或项目级安装（随代码仓库版本控制）。

### 1. Google Antigravity / Gemini CLI 安装

#### 方式 A：全局安装（推荐，一次安装全局可用）
将解压后的 `standalone-project-scaffolder` 目录放置在全局技能目录下：
* **Windows 路径**: `%USERPROFILE%\.gemini\config\skills\standalone-project-scaffolder`  
  （即 `C:\Users\<用户名>\.gemini\config\skills\standalone-project-scaffolder`）
* **Linux / macOS 路径**: `~/.gemini/config/skills/standalone-project-scaffolder`

#### 方式 B：项目级安装（团队协同推荐）
将技能目录放入目标项目的 `.agents/skills/` 路径下：
* 路径：`<项目根目录>/.agents/skills/standalone-project-scaffolder`

#### 安装验证
在 Antigravity 提示词窗口输入：
```text
请检查当前环境中是否已加载 standalone-project-scaffolder 技能，并列出它的主要工具。
```
若 AI 正确识别并列出本技能描述与打桩能力，即说明安装生效。

---

### 2. Cursor / Windsurf / VSCode 安装与配合

在 Cursor 或 Windsurf 中使用时：
1. 将本技能解压至工作区的 `.agents/skills/standalone-project-scaffolder/`；
2. 在项目根目录的 `.cursorrules` 文件中加入以下声明：
   ```markdown
   # 引入工程治理与索引寻路技能
   本项目采用 standalone-project-scaffolder 工程治理规范。
   在执行任何任务前，请务必阅读 references/INDEX.yaml，
   并使用 python tools/dev/reference_cli.py find-for-task --task "<任务描述>" 寻路规约。
   ```
3. 在 Composer 或 Chat 中，直接配合使用本技能提供的 `PROMPT_SUITE.md` 提示词。

---

### 3. Claude Code / Codex / 终端 Agent 安装

1. 将技能包解压至工作区或全局配置目录；
2. 在项目根目录的 `CLAUDE.md` 或 `AGENT.md` 中配置索引 CLI 路径与工作原则；
3. 终端 Agent 可直接通过 Bash/PowerShell 调用 `python tools/dev/reference_cli.py` 执行寻路与校验。

---

## 三、核心机制与目录四象限

通过本技能生成的独立项目仓库，严格划分为四大物理象限：

| 象限编号 | 象限名称 | 包含目录/文件 | 核心职责与访问控制 |
|---|---|---|---|
| **第一象限** | 顶层契约与单线流区 | `spec.md`, `TODO.md`, `references/INDEX.yaml`, `references/docs/` | 唯一的业务目标契约、单线推进清单与权威索引库。人类与 AI 共识中枢。 |
| **第二象限** | 确定性引擎与质量工具区 | `core/`, `schemas/`, `hooks/`, `tools/dev/`, `tests/` | 状态机执行器、Pydantic 参数契约、质量守卫脚本与自动化自检单测。 |
| **第三象限** | 物理数据与运行沙箱区 | `workspace/01_收件箱_放客户文件/`<br>`workspace/runs/<PLAN_ID>/`<br>`workspace/02_发件箱_给客户成品/` | **收件箱**：只读，绝对禁止修改；<br>**runs/00_input**：镜像输入；<br>**runs/01_work**：临时草稿，随用随清；<br>**runs/02_output**：产物区；<br>**发件箱**：仅存放最终封箱交付物。 |
| **第四象限** | 审计日志与验收台账区 | `storage/logs/`, `storage/baselines/`, `ledger/pitfalls/`, `ledger/success/`, `ledger/milestones/`, `ledger/tasks/` | 运行追踪日志、版本基线、踩坑与成功模式沉淀库，以及**分级验收台账**：milestones 记大方向，tasks 记小任务。 |

---

## 四、全生命周期实操流程

### 步骤 1：一键打桩生成自给自足的新工程

当需要启动一个全新的业务项目时，使用脚手架工具一键生成：

```bash
# 方式 A：直接运行技能内置脚手架脚本
python scripts/scaffold_project.py --target "D:/MyProjects/SalesAnalytics" --name "SalesAnalytics"

# 方式 B：通过母工程 init_workspace.py 执行（功能一致）
python tools/dev/init_workspace.py --target "D:/MyProjects/SalesAnalytics" --name "SalesAnalytics" --standalone
```

打桩完成后，目标目录即具备完整的四象限结构、自检单测、规范索引和 AI 治理宪法。

### 步骤 2：验收标准台账登记（大方向与小任务分流）

所有变更必须先入账再开工。台账分两级，均为 JSONL 追加模式，不覆盖历史：

| 台账类型 | 存放位置 | 适用场景 | 登记命令 |
|---|---|---|---|
| 大方向台账 | `ledger/milestones/entries.jsonl` | 框架级调整、里程碑达成、整体方向变更 | `python tools/dev/ledger_cli.py add-milestone` |
| 小任务台账 | `ledger/tasks/entries.jsonl` | 小功能、细节优化、缺陷修复 | `python tools/dev/ledger_cli.py add-task` |

```bash
# 大方向变更（影响面必须申报）
python tools/dev/ledger_cli.py add-milestone \
  --title "迁移到新调度引擎" --reason "旧引擎无法断点续跑" \
  --acceptance "pytest tests/unit" --scope "core/" --impact "框架级"

# 小任务（验收命令必填，缺省拒绝登记）
python tools/dev/ledger_cli.py add-task \
  --title "优化报表渲染速度" --reason "渲染超 30 秒" \
  --acceptance "pytest tests/unit/test_report.py" --scope "tools/reporting/"

# 执行验收并回写状态（Exit code 0 → verified，失败 → rejected 并留验证日志）
python tools/dev/ledger_cli.py verify --id T-20261115-001

# 查看与核验
python tools/dev/ledger_cli.py list --type milestone
python tools/dev/ledger_cli.py validate
```

---

### 步骤 3：撰写项目专有业务规约并注册入库

平台调度逻辑通用，但具体项目的业务规则各有不同（如财务税率、清洗阈值、命名格式）。
严禁将这些规则散落在聊天记录或口头说明中，必须显式入库：

1. **在 `references/docs/` 下编写规约文件**（例如 `references/docs/tax_calc_rules.md`）：
   ```markdown
   # 【财务税率计算与结算规约】
   - 增值税率统一按 13% 计算，计算过程保留 4 位小数，最终结算采用四舍五入保留 2 位小数；
   - 严禁对金额字段做浮点直接判等；
   - 缺失发票号的明细项打入异常隔离表，不可静默抛弃。
   ```

2. **使用 CLI 命令强断言注册进索引库**：
   ```bash
   python tools/dev/reference_cli.py register \
     --id "ref-doc-tax-rules" \
     --category "doc" \
     --path "references/docs/tax_calc_rules.md" \
     --title "财务税率计算规约" \
     --desc "规定增值税率、精度四舍五入与发票缺失隔离红线" \
     --tags "finance" "tax" "calculation"
   ```
   > 若文件路径不存在，CLI 会抛出错误拒绝登记，确保索引的绝对真实有效。

3. **验证索引物理健康度**：
   ```bash
   python tools/dev/reference_cli.py validate
   ```

---

### 步骤 4：AI Agent 全生命周期提示词协同

将本技能配套的 `resources/prompt_suite.md` 提示词按阶段赋予 AI，实现全流程确定性控制：

#### 阶段 1：Agent 标准入职令 (Onboarding)
初次打开项目时发送入职令。AI 通读 `AGENT.md`、`references/INDEX.yaml`、`spec.md` 与 `TODO.md`，建立边界感与执行认知。

#### 阶段 2：规格六段与拆票 (Spec → Tickets)
需求还只是口头描述时，先用 Prompt 8 让 AI 按 `spec.md` §6 写出六段规格（问题、方案、用户故事、实施决策、测试决策、范围外），再按 §7 拆成带阻塞边的垂直切片票据，确认粒度后才开工。票据不是步骤，是任务图。

#### 阶段 3：任务启动前三问对齐 (Three-Question Clarification)
AI 动工前必须回答：
1. **输入与假设**：读取哪个具体文件路径（必须位于收件箱或 runs/00_input），空值与异常如何处置；
2. **影响与测试缝**：改动影响哪些接口，测试写在哪一道公共缝上（优先复用既有缝、取最高层）；
3. **红色命令**：哪一条机器执行命令现在就能跑、且此刻确实是红的。
未经人类确认前，严禁动手写代码。

#### 阶段 4：索引寻路与规范引用 (Index Search)
AI 在执行特定子任务前，先运行寻路命令：
```bash
python tools/dev/reference_cli.py find-for-task --task "计算本月增值税并生成报表"
```
AI 将获得强匹配的规范推荐，仅挂载该规范进行开发，避免上下文过载。

#### 阶段 5：沙箱物理隔离开发 (Sandbox Development)
AI 在 `workspace/runs/<PLAN_ID>/01_work` 中按红绿循环逐片实现，严禁触碰客户原始文件，严禁顺手格式化无关代码。

#### 阶段 6：双轴审查与机器断言 (Two-Axis Review & Assertion)
交付前完整阅读 `CODING_STANDARDS.md`，分别出 Standards 轴（代码是否合规）与 Spec 轴（是否实现规格）报告，两轴不合并排序；运行验收命令与 `pytest tests/unit`，断言完全转绿（Exit Code 0）后方可在 `TODO.md` 打勾。严禁未跑测试口头宣称完成。

#### 阶段 7：证据交付与踩坑沉淀 (Evidence & Pitfall Registration)
交付说明附验证命令原文、改动前后输出对比、回滚风险（单向门/双向门）与爆炸半径；遇到特殊 Bug、环境兼容或数据格式坑时，将经验沉淀到 `ledger/pitfalls/`，防止后续 Agent 踩同样的坑。

#### 阶段 8：成果验收结题封箱 (Deliverable Packaging)
将最终检验通过的成果打包放入 `workspace/02_发件箱_给客户成品/`，同时归档 `REPORT_RECEIPT.html`（含证据段与风险段），完成自包含交付。

---

## 五、CLI 常用命令速查全景表

| 命令类别 | 执行命令 | 功能与说明 |
|---|---|---|
| **工程打桩** | `python scripts/scaffold_project.py --target "路径" --name "名"` | 打桩生成完全自给自足的独立新工程 |
| **母工程打桩** | `python tools/dev/init_workspace.py --target "路径" --name "名" --standalone` | 底座脚本打桩，功能与上一致 |
| **索引全览** | `python tools/dev/reference_cli.py list` | 列出本项目所有已注册的规范资产 |
| **按类过滤** | `python tools/dev/reference_cli.py list --category doc` | 仅查看文档规约（可选 doc/snippet/project/schema） |
| **关键字搜** | `python tools/dev/reference_cli.py search --keyword 关键词` | 模糊搜索标题与描述匹配的规范 |
| **任务寻路** | `python tools/dev/reference_cli.py find-for-task --task "任务描述"` | 智能匹配与当前任务强相关的规范 |
| **注册规范** | `python tools/dev/reference_cli.py register --id <ID> --category doc --path <路径> --title <标题> --desc <描述> --tags 标签1 标签2` | 强断言注册新规范至索引库 |
| **注销规范** | `python tools/dev/reference_cli.py unregister --id <ID>` | 从索引库中安全移除废弃规范 |
| **健康体检** | `python tools/dev/reference_cli.py validate` | 核验索引表中的所有文件在磁盘上是否存在 |
| **单测自检** | `pytest tests/unit` | 执行全量确定性引擎与质量自检测试套件 |

---

## 六、常见疑难排查指南 (Troubleshooting FAQ)

### Q1: AI Agent 总是试图修改 `workspace/01_收件箱_放客户文件` 目录，怎么办？
**解答**：这是大模型常见的就地修改冲动。
* 立即发送配套提示词 `Prompt 5：单线任务沙箱隔离执行与防污染守则令`；
* 检查 `AGENT.md` 是否在项目根目录下，该文件已明文规定收件箱为绝对物理只读；
* 正确操作流：引导 AI 执行 `shutil.copy` 将收件箱数据镜像到 `workspace/runs/<PLAN_ID>/00_input`，在沙箱内部处理。

### Q2: 运行 `reference_cli.py register` 提示 `Target file does not exist`？
**解答**：本架构实施物理真实性强断言。
* 严禁“先在索引画饼，文件还没建”；
* 必须先在磁盘上真实创建文件（如 `references/docs/my_rules.md`），然后再执行注册命令。

### Q3: 运行 `reference_cli.py validate` 报错缺少依赖？
**解答**：本项目仅依赖 Python 标准库与 PyYAML。
* 请确保运行环境中安装了 PyYAML：`pip install pyyaml`；
* 所有工具脚本均内置动态根路径解析（`PROJECT_ROOT`），支持在工程内任意子目录运行。

### Q4: 跨机器或移动目录后，打桩脚本找不到母工程底座？
**解答**：
* 方式一：设置环境变量 `FRAMEWORK_ENGINE_ROOT` 指向底座工程所在目录；
* 方式二：在执行 `scaffold_project.py` 时传入 `--source-engine "底座路径"`；
* 方式三：新打桩生成的独立项目已包含完整的 `tools/dev/init_workspace.py`，可以直接自繁衍。

---

## 七、配套资源索引

本技能内置以下配套核心资源文件（位于 `resources/` 目录下）：
* [prompt_suite.md](prompt_suite.md)：8 套 AI Agent 全生命周期专业实操提示词（含规格拆票与双轴审查）；
* [onboarding_prompt.md](onboarding_prompt.md)：标准入职令快速模板；
* [project_rule_template.md](project_rule_template.md)：专有业务规约标准化 Markdown 模版；
* [scaffold_project.py](../scripts/scaffold_project.py)：独立工程一键打桩自动化执行脚本。
