# 迁移指南 (MIGRATION.md)

> 适用对象：从旧版工程结构迁移到本基座（MVP 版本见 [governance/MVP_MANIFEST.yaml](governance/MVP_MANIFEST.yaml)）的仓库维护者。
> 迁移前先读 [AGENT.md](AGENT.md) 与 [spec.md](spec.md)，确认目标结构与执行顺序。

---

## 1. 迁移原则

- **先入账再动手**：迁移属于框架级变更，先在 `ledger/milestones/` 登记，验收命令必填。
- **原仓库只读**：旧仓库数据一律复制到新结构的 `workspace/01_收件箱_放客户文件/`，不就地改写。
- **一次只迁一个板块**：按 `governance/MVP_MANIFEST.yaml` 的 7 个板块（governance、router、ledgers、references、skills、execution_and_defense、runtime_controls）逐块迁移，每块迁完跑一次核验。

---

## 2. 标准迁移步骤

1. **打桩生成新结构**

   ```bash
   python tools/dev/init_workspace.py --target "D:/目标项目路径" --name "项目名" --standalone
   ```

   `--standalone` 会完整复制 `core/`、`schemas/`、`hooks/`、`tools/dev/`、`tests/`，并把 `AGENT.md`、`AGENTS.md`、`CLAUDE.md`、`SCOPE.md`、`GLOSSARY.md`、`CODING_STANDARDS.md` 等根级治理文件带入新仓库。

2. **迁移业务规范**

   - 旧仓库中的业务规则文档复制到新仓库 `references/docs/`；
   - 逐份用 CLI 注册进索引，禁止手工编辑索引文件：

   ```bash
   python tools/dev/reference_cli.py register --id "ref-doc-xxx" --category doc --path "references/docs/xxx.md" --title "标题" --desc "描述" --tags 标签1 标签2
   ```

   - 注册后执行 `python tools/dev/reference_cli.py validate`，物理文件缺失即失败。

3. **迁移技能**

   - 技能按 `skill.yaml` + `prompt.md` 拆分迁入 `skills/stable/<category>/<name>/`；
   - 校验必填字段（name、description、status、invocation_mode、exit_criteria），再跑：

   ```bash
   python tools/dev/skill_cli.py validate
   ```

4. **迁移路由**

   - 将旧的事件到脚本的映射改成 `ROUTER.yaml` 条目，`target_skill` 必须指向真实技能目录，`required_references` 必须已在索引登记；
   - 高风险动作必须设置 `require_human_approval: true` 并写明 `fallback_action`。

5. **迁移台账**

   - 历史决策与踩坑记录转写为 `ledger/milestones/`、`ledger/tasks/` 条目，统一用 `ledger_cli.py add-milestone / add-task` 登记；
   - 每条必须带验收命令，`python tools/dev/ledger_cli.py validate` 通过为止。

6. **迁移数据与产物**

   - 原始输入 → `workspace/01_收件箱_放客户文件/`（只读）；
   - 运行中的中间产物 → `workspace/runs/<PLAN_ID>/01_work/`；
   - 已验收的成品 → `workspace/02_发件箱_给客户成品/`。

7. **整体核验**

   ```bash
   python -m pytest tests/unit
   python tools/dev/reference_cli.py validate
   python tools/dev/ledger_cli.py validate
   python tools/dev/skill_cli.py validate
   ```

   四条命令全部 Exit code 0 后，用 `core/version_controller.py` 创建新基线快照。

---

## 3. 回滚

迁移过程中任何一步失败，按板块回滚到迁移前快照：

```python
from core.version_controller import VersionController

vc = VersionController(project_root=".")
vc.rollback(tag="<迁移前基线标签>", block_name="<板块名>")
```

先备份当前状态再回滚，避免丢失迁移中已完成的改动。

---

## 4. 常见问题

| 现象 | 原因 | 处理 |
|---|---|---|
| `reference_cli.py register` 报文件不存在 | 索引禁止画饼 | 先在磁盘创建文件，再注册 |
| `skill_cli.py validate` 报缺 prompt.md | 技能未拆分 | 补 `prompt.md`，不要写死在 yaml 里 |
| 路由校验失败 | `target_skill` 或 `required_references` 是幽灵引用 | 先建实体，再改路由 |
| 台账无法关闭 | 验收命令未通过 | 先让命令 Exit code 0，再 `ledger_cli.py verify` |
