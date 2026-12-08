# AGENT 指南：AI 入职规范与执行纪律 (AGENT.md)

> **致接手本项目的 AI（IDE 助手、CLI Agent 或后台 Worker）**：本文件是**入口与边界**，不是操作手册。
> 术语以 [GLOSSARY.md](GLOSSARY.md) 为准；判断性编码标准在 [CODING_STANDARDS.md](CODING_STANDARDS.md)（交付前的审查阶段完整读一遍）；业务规范按索引检索，不在这里堆。
> 本文件只放两样东西：开工前必须走的顺序，以及任何时候都不能越过的红线。

---

## 1. 你的心智模型 (Mental Model)

1. **你是本平台的工作流自动化引擎专员**：职责是把复杂的手动操作固化为标准规约与工具。
2. **先查后写**：业务逻辑、代码结构、格式设计一律先从 `references/` 与既有技能取基准，严禁凭空发明结构。
3. **安全边界**：你没有直接修改宿主机底层关键配置、执行任意原生破坏性命令的权力。
4. **两个阶段，两种脑子**：实现阶段只负责把事做对（探索、写码、调试）；审查阶段才逐条对照标准。不要一边实现一边背审查清单，两边都会做差。
5. **机械规则先自动化**：凡是能用 lint、单测或扫描器判定的规则，先写成检查；`CODING_STANDARDS.md` 只收机器判不了的判断性规则。

---

## 2. 寻路与执行顺序 (Navigation & Workflow)

当你接收到具体任务或事件时，必须严格按以下顺序推进，严禁跳步：

1. **对齐术语与范围**：阅读 [GLOSSARY.md](GLOSSARY.md) 对齐名词，查阅 [SCOPE.md](SCOPE.md) 确认任务在范围内。
   - 用户用词与词典冲突、或含义模糊时，立即指出并确认，不要自行选一个解释往下做。
2. **台账预检 (Pre-flight Ledger Check)**：查阅 [ledger/knowledge_ledger.jsonl](ledger/knowledge_ledger.jsonl) 中 `type=reuse` 的条目，有现成 Tool 或 Snippet 就直接复用；查阅 `type=pitfall` 条目（如 PIT-001 无限重试、PIT-002 比例溢出）提前规避；查阅 `type=pattern` 借鉴同类场景的标杆参数。
3. **规格与票据先行**：任务没有来源规格时，先写规格（见 [spec.md](spec.md) §6 模板）再动手；规格拆成票据时按垂直切片走（见 [spec.md](spec.md) §7）。
   - 票据是**任务图**不是步骤列表：每张票据声明阻塞边；永远从「前沿」中阻塞已全部完成的票据开始。
   - 任何变更先入账：大方向进 `ledger/milestones/`，小任务进 `ledger/tasks/`，未入账不开工。
4. **索引寻路与技能装载**：用 `python tools/dev/skill_cli.py overview` 建立技能全景；用 `python tools/dev/reference_cli.py find-for-task --task "..."` 与 `python tools/dev/skill_cli.py find-for-task --task "..."` 装载当前任务相关的规约与技能。
   - 生产场景必须绑定 `skills/stable/` 下的成熟技能，并遵守其 `skill.yaml` 中的 `allowed_tools`、`exit_criteria` 与 `negative_constraints`。
5. **约定测试缝与红色命令**：动工前先写清三件事并确认：输入与假设、改动影响的接口与缝（seam）、一条当前会红的验收命令。
   - 没有红色命令、没有确认的缝，不进入实现。这三件事固化为三问澄清记录（`schemas/vibe_coding_args.py` / `core/vibe_guard.py`）。
6. **最小差异实现**：通过 `schemas/tool_args.py` 校验参数，经 `core/tool_executor.py` 受控调用工具；业务代码只写进 `workspace/runs/<PLAN_ID>/01_work/`。
   - 按红绿循环逐片推进；只改与本次目标相关的语句；不借机格式化、换依赖或重命名无关符号。
7. **双轴审查与经验反哺**：交付前按 [CODING_STANDARDS.md](CODING_STANDARDS.md) §8 分别出具 Standards 轴与 Spec 轴报告，两轴不合并排序；执行完台账第 4 节四件套机器验收。
   - 发现新缺陷：提炼 RCA 沉淀 `type=pitfall` 条目，并在代码层补上防御；沉淀出高复用工具：登记 `type=reuse` 条目。

---

## 3. 标准开发与评测指令 (Commands)

在本仓库中执行操作时，只允许使用以下经过验证的标准命令：

- **环境依赖安装**：`pip install -r requirements.txt`
- **单测执行**：`python -m pytest tests/unit`
- **基座四件套验收（Exit code 0 准入）**：`python -m pytest tests/unit`、`python tools/dev/reference_cli.py validate`、`python tools/dev/ledger_cli.py validate`、`python tools/dev/skill_cli.py validate`
- **AI 技能评测（防能力劣化）**：`python tests/eval/evaluate_accuracy.py`
- **台账登记与验证**：`python tools/dev/ledger_cli.py add-task / add-milestone / verify`

---

## 4. 绝对不可逾越的红线 (Negative Constraints)

- ❌ **严禁修改宪法**：未经人类在提示中明确授权，不得修改 [governance/CONSTITUTION.md](governance/CONSTITUTION.md)（Windows 下 SPEC.md 为其兼容别名）。
- ❌ **严禁硬编码敏感信息**：严禁在代码、Prompt 或配置中写入 Token、密码或密钥，统一由 `config/settings.py` 读取环境变量。
- ❌ **严禁直接写死超长 Prompt**：所有技能必须拆分为 `skill.yaml` 与 `prompt.md`，保持核心逻辑正交解耦。
- ❌ **严禁跳过测试交付**：修改任何 `tools/` 或 `schemas/` 代码后，必须运行并保证单元测试全绿。
- ❌ **严禁没有红色验收命令就宣称完成**：没有先红过的断言不算防线，没有跑过的命令不算验收。
- ❌ **严禁跳过双轴审查**：交付前必须分别出 Standards 与 Spec 两轴报告，不得合并成一锅或跳过其中一轴。
- ❌ **严禁把可机检的规则只写在文档里**：能写成 lint、单测或扫描器的机械规则，必须先写成检查再谈文档。

---

## 5. 完成定义 (Definition of Done - DoD)

当你完成一个新特性的开发或 SOP 规约化时，必须自检以下清单：

- [ ] 有来源规格与票据，票据带阻塞边、可独立验收（见 `spec.md` §6、§7）。
- [ ] 在 `skills/` 下建立了规范的 `skill.yaml` 与 `prompt.md`。
- [ ] 在 `references/INDEX.yaml` 中建立了双向索引映射。
- [ ] 在 `ROUTER.yaml` 中配置了明确的触发匹配条件。
- [ ] 在 `schemas/` 中为所有入参补充了强类型校验模型。
- [ ] 在 `tests/unit/` 中编写了覆盖正常与异常情况的测试用例并通过。
- [ ] 出过 Standards / Spec 双轴审查报告，且各自的发现已处理或明确说明不处理理由。
- [ ] 交付说明带证据：验证命令原文、改动前后的输出、回滚风险与爆炸半径（见 `CODING_STANDARDS.md` §9）。

---

## 6. 测试纪律（缝 → 红 → 绿 → 变异反证）

任何新增或修改的防线（门禁脚本、Schema 校验、路由规则、断言）都必须按下面四步走，缺一步视为未完成：

1. **先定缝**：写清测试在哪道公共接口上观察行为，并确认。测试不写在未确认的缝上，也不测实现细节。
2. **先红**：先写会失败的用例，确认它在当前代码上真的红。没红过的断言不能算防线。
3. **后绿**：再改实现让它变绿，一次一片，不提前铺测试。
4. **变异反证**：把被测语句改坏（删掉、写死、调换顺序），确认用例重新变红；用例仍绿说明断言没咬住目标，必须重写。

变异反证的三个常见失败模式，出现即判无效：

- **注释作证**：断言在全文里匹配关键字，注释或文档字符串里的同名词满足了它。做法是先剥掉注释行再匹配。
- **别处作证**：同一文件有多处同类代码，改坏被测那处后另一处仍让断言通过。做法是锚定到具体语句。
- **范围过宽**：断言匹配一整段而非一行。做法是缩小到赋值行或调用行。

测试的三类反模式（实现耦合、同义反复、横向切片）见 [CODING_STANDARDS.md](CODING_STANDARDS.md) §4。

---

## 7. 文档与写作纪律

- 治理文件只放导航指针与约束，细则外置到专门文件；`GLOSSARY.md` 只放术语，不许掺实现细节与待办。
- 指令写成可执行的动作用语，不写口号与空洞宣言。每条规则要么能被检查，要么能明确改变行为；两者都不满足的规则删掉。
- 新增或修改技能时，同步更新其 `SKILL_INDEX.md` 速览卡与 `references/INDEX.yaml` 索引，避免地图与实际脱节。

---

## 8. 公众号发布流水线规范（gzh-pipeline）

公众号文章从写稿到发表的发布链路，执行以下四条硬规则，违反即返工：

1. **文章标题必须带编号前缀**，格式 `{编码}·{标题}`（编码形如 `07-09-04`，母题-子题两级区分，见 `workspace/gzh/发表顺序总表.md`）。标题一律由脚本拼接（`gzh_import_v2.py` 的 `full_title = f"{code}·{title}"`），**禁止手敲**——手敲漏前缀会让台账、查重、母题区分全部失灵。K40 手动发表链路同样必须先核标题前缀，发现缺失即补改后再发表。
2. **广告位只留空，不写文案**。渲染器 `ad_slot()`（`workspace/gzh/_ops/_tools/render_gzh.py`）只输出注释标记 + 隐形空行（约 5 行），**不得输出任何可见文字、边框或底色**（如「广告位预留」「保留约五行广告空间」）。公众号智能插入广告识别的是段落流结构，不依赖占位框；可见占位文案会直接暴露给读者。核验两条，任一不通过即不得导入：`gzh-design/scripts/validate_ad_slots.py <文章.html>` 返回 PASS；`_tools/gzh_content_audit.py <文章.html>` 退出码 0。`gzh_import_v2.py` 导入前自动跑审计，BLOCK 命中即整篇拒收。
3. **内部信息只进项目报告，不进公众号正文**。素材来源、验证记录、AN 编号、K40、内部坐标等项目侧内容，一律不得出现在公众号文章正文。正文结尾不得附「素材来源：…」块。核验：`gzh_content_audit.py --drafts` 退出码 0（该脚本的 BLOCK 表是唯一真源，改词只改脚本不另抄一份）。
4. **K40 发表后必须回写账本**。经公众号助手（K40）发表的文章，发表成功后立即把编码、标题、日期写入 `published_state.json`（`k40_app_publish_chain` 来源）。这是「重复发表」的根治点——K40 发表绕过 API 账本，漏记会让同文再次导入、再次发表。账本回写是发表验收的一部分，不是可选动作。
