# 通用工程基座开发与交付规约
> 登记 ID: ref-doc-platform-base-rules
> 归档位置: references/docs/platform_base_rules.md
> 适用范围: 本通用工程基座及其派生的各类工程任务

---

## 一、四象限沙箱纪律

本基座采用四象限沙箱组织所有工作产物，任何任务必须按数据流向依次经过下列区域，禁止跨区滞留或越级投放。

1. **收件箱（inbox）只读**：收件箱存放输入资料与外部投递内容，任何 Agent 与脚本不得改写、删除或在其中新建文件。只允许读取，若需加工，先复制到草稿区再操作。
2. **草稿收敛在 workspace/runs/<PLAN_ID>/01_work**：每个计划必须拥有唯一 PLAN_ID，其全部中间产物、脚本草稿、临时数据只能写入该计划专属的 01_work 目录。禁止把草稿散落到仓库根目录或其他计划目录。
3. **产物进 workspace/runs/<PLAN_ID>/02_output**：经过机器验收通过的可交付中间产物从 01_work 提升到同计划下的 02_output 目录。02_output 只接收验收通过的产物。
4. **最终成品进发件箱（outbox）**：对外交付的最终成品从 02_output 投递到发件箱。发件箱只接受最终成品，不得包含任何过程草稿或调试文件。

**准入判定**：
1. 01_work 中允许出现草稿，02_output 与发件箱中不允许出现草稿。
2. 任一文件的位置与其所处象限职责不符，即判定为违规，必须先迁移到正确象限再继续。
3. 收件箱发生任何写入即判定为违规。

**验收命令**：
```
python tools/dev/reference_cli.py validate
```
该命令须返回 Exit code 0，用于确认规约索引可寻址且沙箱规约本身在线。象限归属的最终核对以台账验收命令（见第三条）绑定的人工指定检查命令为准。

---

## 二、机器验收铁律

一切完成声明必须绑定具体命令，且以该命令返回 Exit code 0 作为唯一准入条件，禁止任何形式的口头宣称或主观判断。

1. **完成必须可判定**：任何任务、子任务、里程碑宣称完成前，必须存在一条可重复执行的验收命令。命令必须写入台账的 acceptance.command 字段。
2. **Exit code 0 准入**：只有验收命令实际执行且返回 Exit code 0，才允许把状态从 registered 推进到 verified。返回非 0 值时，状态置为 rejected，禁止宣布完成。
3. **禁止口头宣称**：以下表述在没有绑定命令和 Exit code 0 证据时一律无效，包括但不限于「已完成」「已修复」「已验证」「应该没问题」「看起来正确」。
4. **证据留痕**：每次验收必须由 ledger_cli.py verify 执行并回写 verification_log，记录命令、退出码、通过标志与时间戳。

**验收命令**：
```
python tools/dev/ledger_cli.py validate
python tools/dev/ledger_cli.py verify --id <台账记录ID>
```
1. validate 须返回 Exit code 0，确认所有记录均含验收命令且状态合法。
2. verify 须返回 Exit code 0，确认目标记录的验收命令真实通过并回写 verified 状态。

---

## 三、台账纪律

两级台账是任务登记与验收的唯一权威记录，遵循先登记后开工原则。

1. **大方向变更进 ledger/milestones**：涉及框架级调整、架构演进、跨模块影响面、里程碑节点的事项，以 add-milestone 登记到 ledger/milestones。
2. **小任务进 ledger/tasks**：局部修改、单点优化、细节修复、单一文件内的调整，以 add-task 登记到 ledger/tasks。
3. **先登记后开工**：任何实施动作开始前，必须先取得台账 ID。未登记即开工的产出不予验收，必须先补登记并说明补登原因。
4. **登记必填要素**：每条记录必须包含 title、reason、scope、acceptance.command。大方向记录还须填写 impact。关联规约填入 refs，指向 references/INDEX.yaml 中的规范 ID。
5. **状态机约束**：记录状态只允许 registered、verified、rejected 三者之一，状态变更只能通过 verify 命令回写，禁止手工编辑台账文件改状态。

**验收命令**：
```
python tools/dev/ledger_cli.py validate
python tools/dev/ledger_cli.py list --type milestone
python tools/dev/ledger_cli.py list --type task
```
上述命令均须返回 Exit code 0，分别确认台账完整性以及大方向记录与小任务记录的可追溯性。

---

## 四、索引寻路纪律

编写业务代码前必须先通过索引 CLI 查询适用规约，以最小上下文对齐规范，禁止跳过寻路直接编码。

1. **先寻路后编码**：任何业务代码落地前，先执行 find-for-task，以任务描述为输入，取得推荐规约列表。
2. **最小上下文对齐**：只通读推荐命中的规约文件，按关联度从高到低对齐要求。不命中时可参照标准工程习惯执行，但仍须保留寻路命令的执行记录。
3. **规范变更同步入索引**：新增或修订规约文件后，必须通过 register 命令把条目登记到 references/INDEX.yaml，强断言物理文件存在，杜绝幽灵引用。
4. **索引健康自检**：规约注册完成后执行 validate，确认所有条目物理可寻址。执行 list 确认条目已出现在清单中。

**验收命令**：
```
python tools/dev/reference_cli.py find-for-task --task "<当前任务描述>"
python tools/dev/reference_cli.py register --id <规范ID> --category doc --path <规约路径> --title <标题> --desc <用途描述> --tags <标签列表>
python tools/dev/reference_cli.py validate
python tools/dev/reference_cli.py list
```
上述命令均须返回 Exit code 0。validate 输出须为全量验证通过，list 输出须包含目标规范条目。

---

## 五、通用交付物质量标准

所有交付物必须满足下列质量底线，任一不满足即判定为不合格交付。

1. **UTF-8 编码**：所有文本类交付物（Markdown、YAML、JSON、Python 源码、配置文件）必须以 UTF-8 编码保存，禁止使用其他本地编码导致乱码。
2. **命名规范**：最终产物文件名统一采用小写中划线命名，例如 platform-base-rules.md。禁止大写字母、下划线、空格与中文混入文件名。
3. **SHA-256 登记**：交付前必须由机器计算交付物的 SHA-256 哈希值，并把哈希与文件路径一并登记到对应台账或清单中。禁止手工填写或臆造哈希值。
4. **草稿隔离**：中间草稿不得混入交付区（02_output 与发件箱）。交付区内只允许出现验收通过且已登记 SHA-256 的最终成品。

**准入判定**：
1. 编码不符、命名不符、缺 SHA-256 登记、交付区混入草稿，任一项命中即禁止交付。
2. 交付前须重新执行参考索引与台账的 validate 命令，均返回 Exit code 0 方可交付。

**验收命令**：
```
python tools/dev/reference_cli.py validate
python tools/dev/ledger_cli.py validate
python -m pytest tests/unit
```
上述命令均须返回 Exit code 0。pytest 用于确认交付物相关单元的回归测试全部通过。
