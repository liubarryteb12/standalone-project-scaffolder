# 技能指令：新业务接入规约装载

## 适用场景
当本项目需要接入一个新业务方向，且该业务有专属的处理 SOP 时，使用本技能装载项目级规约。

## 项目级技能纪律
1. 项目专属 SOP 写入 `project_skills/<技能名>/`，不写入全局 `skills/`。
2. 每个技能必须包含 `skill.yaml` 与 `prompt.md`，元数据字段完整。
3. 技能的 `required_references` 必须指向 `references/INDEX.yaml` 中已登记且物理存在的资产。
4. 运行 `python tools/dev/skill_cli.py validate` 确认两层技能元数据全部合法。
5. 运行 `python tools/dev/skill_cli.py sync-index` 把项目级技能同步进 `project_skills/INDEX.yaml`。

## 检索与装载
- 任务开始前运行 `python tools/dev/skill_cli.py find-for-task --task "<任务描述>"` 获取推荐技能。
- 项目级技能与全局技能同名时，项目级覆盖全局级，实现项目定制而不改框架内核。
