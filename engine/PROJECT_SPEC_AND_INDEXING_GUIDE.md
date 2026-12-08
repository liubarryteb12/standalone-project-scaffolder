# 【权威指南】新项目构建、专有规范注册与索引寻路全景指南 (PROJECT_SPEC_AND_INDEXING_GUIDE.md)

> **核心哲学**：一条线拉到底 · 索引驱动寻路 · 最小上下文对齐 · 机器命令严苛断言  
> **适用对象**：人类架构师、开发者、以及接手项目开展业务分析与编码的 AI Agent。

---

## 一、为什么必须采用“索引驱动 + 专有规范挂载”？

在传统大模型开发中，常见以下两种极端失败模式：
1. **失控模式 A（全局强灌）**：把几万行文档和十几个项目的需求全塞进 Prompt，导致严重注意力稀释（Attention Dilution），模型答非所问、频出幻觉；
2. **失控模式 B（盲盒乱猜）**：没有任何索引，把一堆散碎文件扔在根目录，模型像无头苍蝇一样盲目遍历，甚至凭空猜测业务公式。

**本体系的解决方案**：
*   **公共底座不变**：调度、熔断、强类型断言、三问守卫、单测框架永远固化在平台底座中，**跨项目 100% 复用**；
*   **业务规范归位**：每个项目独有的计算公式、舍入精度、排错规则、格式要求，沉淀为单独的 Markdown 文档，存放在 `references/docs/` 中；
*   **索引全局统筹**：在 `references/INDEX.yaml` 中登记元数据（ID、路径、标签、用途说明）。AI Agent 在启动任务前，**顺着索引按图索骥，只挂载与当前步骤直接相关的专有规范**。

---

## 二、新项目创建与快速打桩（30 秒落盘）

### 方式 1：Windows 双击一键启动
在项目根目录直接运行 `python tools/dev/init_workspace.py --target "projects/<项目名>" --name "<项目名>" --standalone` 即可打桩。

### 方式 2：CLI 命令行初始化
```bash
python tools/dev/init_workspace.py --target "projects/My_New_Project" --name "My_New_Project" --type "general"
```

初始化完成后，脚手架已自动就绪如下骨架：
*   `spec.md`：本项目专属的需求规格说明书；
*   `TODO.md`：本项目推进的唯一法定真源（单线进度条）；
*   `references/INDEX.yaml`：本项目规范注册与索引总表；
*   `references/docs/my_new_project_rules.md`：本项目专有业务计算与交付红线初始模版；
*   `workspace/01_收件箱_放客户文件`：只读原始输入区；
*   `workspace/runs/PLAN_MY_NEW_PROJECT/`：三态动态沙箱 (`00_input`, `01_work`, `02_output`)；
*   `workspace/02_发件箱_给客户成品`：客户成品交付包区。

---

## 三、如何为项目撰写并注册专有工作规范？

### 步骤 1：撰写业务规范文件
在 `references/docs/` 目录下创建具体的业务规约 Markdown 文件（如 `references/docs/invoice_tax_rules.md`）：
```markdown
# 发票税额计算与舍入规范
1. 金额必须保留两位小数，采用银行家舍入法；
2. 缺失税号的记录必须打入异常表，不可静默跳过；
3. 输出结果必须保存为 UTF-8 编码的 CSV 格式。
```

### 步骤 2：注册到索引表 (references/INDEX.yaml)
既可以手动在 `references/INDEX.yaml` 追加，也可以直接使用框架自带的注册 CLI：
```bash
python tools/dev/reference_cli.py register \
  --id "ref-doc-invoice-tax-rules" \
  --category "doc" \
  --path "references/docs/invoice_tax_rules.md" \
  --title "发票税额计算与舍入规范" \
  --desc "规定财务发票税额计算的舍入算法与空值处理策略" \
  --tags "finance" "tax" "invoice"
```

> [!IMPORTANT]
> 注册工具具备**物理存在性强断言**：如果指定的 `--path` 在磁盘上不存在，注册工具会立即报错拒绝，彻底杜绝虚假挂载。

---

## 四、AI Agent 如何顺着索引进行寻路？

在执行任何分析与编码动作前，AI Agent 必须遵循以下法定流程：

1.  **根据当前步骤描述检索索引**：
    AI 调用 `ReferenceManager.find_specs_for_task(task_description)` 或 CLI 命令：
    ```bash
    python tools/dev/reference_cli.py find-for-task --task "执行税额计算与发票流水比对"
    ```
    系统将返回强匹配的规范列表（如 `references/docs/invoice_tax_rules.md`）。
2.  **定向加载规范并对齐**：
    AI 仅加载命中的规约文件，并将其中的业务红线提炼到三问澄清记录中（`ClarificationRecord`）。
3.  **在沙箱中写代码**：
    AI 严格在 `workspace/runs/<PLAN_ID>/01_work` 中实现业务逻辑，代码严格遵循该规范。
4.  **机器退出断言验证**：
    执行 `spec.md` 绑定的 `verify_commands`，机器退出码为 `0` 方可打勾推进。

---

## 五、工程流：规格 → 票据 → 审查（与索引寻路配套）

索引解决「读什么规范」，工程流解决「按什么顺序做」：

1. **写规格**：按 [spec.md](spec.md) §6 六段模板落笔，只写决策，不写路径与代码；测试缝先与人类确认。
2. **拆票据**：按 [spec.md](spec.md) §7 切成带阻塞边的垂直切片，每条验收标准 1:1 绑定验证命令（E11/E12），从「前沿」取票。
3. **最小差异实现**：红绿循环逐片推进，改动落在 `workspace/runs/<PLAN_ID>/01_work/`。
4. **双轴审查**：交付前完整读 [CODING_STANDARDS.md](CODING_STANDARDS.md)，分别出 Standards 轴与 Spec 轴报告，禁止合并排序。
5. **证据交付**：附验证命令原文、改动前后输出、回滚风险与爆炸半径，四件套验收命令全绿后才可勾选 `TODO.md`。

术语（缝、垂直切片、阻塞边、前沿、双轴审查）统一定义在 [GLOSSARY.md](GLOSSARY.md)。

---

## 六、常用工具命令速查表

| 操作意图 | 执行命令 |
|---|---|
| 查看所有已登记规范 | `python tools/dev/reference_cli.py list` |
| 按分类过滤查看规范 | `python tools/dev/reference_cli.py list --category doc` |
| 按关键词/标签检索 | `python tools/dev/reference_cli.py search --keyword retry` |
| 根据任务自动推荐规范 | `python tools/dev/reference_cli.py find-for-task --task "接口开发"` |
| 全量核验索引物理有效性 | `python tools/dev/reference_cli.py validate` |
| 初始打桩全新工作区 | `python tools/dev/init_workspace.py --target ./new_proj --name Demo` |
