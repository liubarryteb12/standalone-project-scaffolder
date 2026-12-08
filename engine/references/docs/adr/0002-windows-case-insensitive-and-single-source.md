# ADR 0002: Windows 大小写不敏感下的单真源约定（spec.md 与 SPEC.md 同 inode）

- **状态**: Accepted (已采纳)
- **决策者**: 架构组
- **决策日期**: 2026-11-16

---

## 背景与问题陈述
本基座在 Windows NTFS 上开发与运行，文件系统默认大小写不敏感。实测 `spec.md` 与 `SPEC.md` 指向同一个 inode（同一份物理文件），因此无法把「业务需求规格」与「架构宪法」分别放进仅大小写不同的两个文件。

历史做法同时引用 `SPEC.md` 与 `spec.md`：治理编译器早期按 `SPEC.md` 查找宪法，业务文档又把 `spec.md` 当作需求规格。在 Windows 上两者实际是同一份内容，表现为「改一处、两处同时变」；在大小写敏感的 Linux 上则可能真的分裂为两份并逐渐漂移。该歧义会让宪法真源与业务规格边界失守。

## 决策内容
1. **宪法真源唯一**：架构宪法统一放在 `governance/CONSTITUTION.md`，作为唯一权威文本。
2. **编译器带回退**：`core/governance_compiler.py` 优先读取 `governance/CONSTITUTION.md`，仅当该文件缺失时才回退到 `SPEC.md`，保证历史项目平滑过渡。
3. **业务规格统一小写**：业务需求规格统一使用小写 `spec.md`，它是项目目标与阶段任务的唯一载体。
4. **SPEC.md 视为兼容别名**：仓库中的 `SPEC.md` 不再承载独立宪法语义，仅作为 Windows 大小写兼容别名存在；文档与代码引用宪法时一律指向 `governance/CONSTITUTION.md`，引用业务规格时一律指向 `spec.md`。
5. **版本统一**：本次基线升级把治理版本统一为 `2.0.0`，`governance/CONSTITUTION.md` 与 `references/INDEX.yaml` 的 version 字段保持一致。

## 影响与后果
### 积极影响
- 消除了 Windows 上同 inode 导致的「宪法与需求混写」陷阱，单真源边界清晰。
- 编译器带回退逻辑后，旧仓库即使只有 `SPEC.md` 也能通过治理审计，迁移成本低。
- 文档、代码与测试对宪法路径的引用口径统一，减少寻路歧义。

### 妥协与代价
- 在大小写敏感的文件系统上仍可能出现 `SPEC.md` 与 `spec.md` 两份文件，需靠约定与评审保证 `SPEC.md` 不写入独立内容。
- 阅读者需要记住两个名字的分工：`CONSTITUTION.md` 管宪法，`spec.md` 管业务需求。
