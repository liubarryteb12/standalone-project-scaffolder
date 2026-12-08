# 项目级技能分层架构与检索规约
> 登记 ID: ref-doc-project-skills-arch
> 归档位置: references/docs/project_skills_architecture.md
> 适用范围: 本通用工程基座及其派生的所有项目

---

## 一、分层模型：全局精简核心，项目按需适配

技能资产分为两层，职责严格分离：

1. **全局技能层 skills/**：随框架走，只保留跨项目通用、少而精的核心技能。该层由框架维护者升级，项目不得随意改动。
2. **项目技能层 project_skills/**：随项目走，每个项目按自身特性按需安装。该层随项目仓库交付，项目结束时一并归档。

判定原则：如果一个技能只在某个或某几个项目里有意义，归入 project_skills；只有被绝大多数项目复用且高度稳定的能力，才进入全局 skills。

## 二、目录契约

每个技能是一个独立目录，必须包含两个文件：

1. `skill.yaml`：技能元数据，必填字段为 name、description、status、invocation_mode、exit_criteria，另可声明 title、category、keywords、applicable_tags、required_references、allowed_tools、negative_constraints。
2. `prompt.md`：技能被装载时注入 AI 的指令与 SOP 全文。

项目技能层根目录下维护 `project_skills/INDEX.yaml`，作为本项目已安装技能的权威清单。

## 三、覆盖与检索纪律

1. **项目级优先**：项目级技能与全局技能同名时，项目级覆盖全局级，实现项目定制而不修改框架内核。
2. **任务定向寻路**：AI 在开始任务前，运行 `python tools/dev/skill_cli.py find-for-task --task "<任务描述>"` 获取推荐技能，按最小上下文对齐原则装载。
3. **物理存在性强断言**：技能与引用必须真实存在，`required_references` 指向的资产必须在 `references/INDEX.yaml` 登记且物理可寻址。
4. **索引双向同步**：新增或修订项目级技能后，运行 `python tools/dev/skill_cli.py sync-index` 同步 `project_skills/INDEX.yaml`。

## 四、验收命令

```
python tools/dev/skill_cli.py validate
python tools/dev/skill_cli.py list
python tools/dev/skill_cli.py sync-index
python -m pytest tests/unit
```

上述命令均须返回 Exit code 0。`validate` 确认两层技能元数据合法，`list` 确认项目级优先关系正确，`sync-index` 确认项目技能已纳入索引。

## 六、Agent 快速上手与省 token 约定

目标：让 AI agent 用一次调用掌握全部技能版图，杜绝逐个打开 skill.yaml 或 prompt.md 造成的上下文浪费。

### 会话开始：先看全貌，二选一

1. 首选命令：`python tools/dev/skill_cli.py overview`。打印一张紧凑 markdown 速览卡，分项目级（随项目走）与全局核心（随框架走）两块，每技能一行，含 name、一句话说明与 tags。9 个技能时整卡约 1400 字节，约 400 tokens。
2. 等价快照：直接读 `project_skills/SKILL_INDEX.md`。该文件内容与 `overview` 输出一致，随项目仓库走，agent 可直接读取，不依赖执行命令。`sync-index` 或 `refresh-index-card` 会刷新它。

对照：逐个打开全部 skill.yaml 与 prompt.md 约 4700 tokens。`overview` 或 `SKILL_INDEX.md` 把它压到约 400 tokens，约为原来的十分之一。

### 命中之后：按需取全文

1. 定位：`python tools/dev/skill_cli.py find-for-task --task "<任务描述>"`。按任务描述返回最相关的少数技能，进一步缩小范围。
2. 取全文：`python tools/dev/skill_cli.py show --name <技能名>`。仅对已命中的单个技能取元数据与 prompt.md 全文，严禁批量展开。

机器消费场景用 `python tools/dev/skill_cli.py index --json`，输出精简 JSON（name/layer/path/title/description/tags/invocation_mode），不含 prompt 全文，便于程序索引与检索，输出量同样远小于全量遍历。

### 硬约束

1. 严禁一上来逐个打开所有 skill.yaml 与 prompt.md，必须先 `overview`（或读 `SKILL_INDEX.md`）建立全局认知。
2. 规约变化后运行 `python tools/dev/skill_cli.py refresh-index-card` 刷新快照，或运行 `sync-index` 同时同步 INDEX.yaml 与 SKILL_INDEX.md，保持快照与扫描结果一致。
