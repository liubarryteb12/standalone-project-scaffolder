# 独立工程脚手架套件 v1.3.0（技能 + 底座）安装说明

打包日期：2026-11-23

## 一、包里有什么

```
standalone-scaffolder-suite/
├── INSTALL.md                      # 本文件
├── standalone-project-scaffolder/  # 技能本体（放全局技能目录即可被 AI 识别）
└── engine/                         # 底座工程（generator：打桩时复制框架与规约）
    ├── core/ schemas/ hooks/ governance/ tools/ tests/ skills/ project_skills/
    ├── references/                 # 规范索引 + 示例规约 + 片段
    ├── ledger/                     # 空台账 + 知识台账样例
    ├── storage/ workspace/         # 只保留代码与空骨架
    ├── AGENT.md CODING_STANDARDS.md SPEC_TEMPLATE.md ROUTER.yaml ...
    └── .agents/skills/standalone-project-scaffolder/   # full 模式随项目复制的技能副本
```

底座是「生成器」，不是业务项目：ledger、storage/logs、workspace 均为空骨架，`ledger/knowledge_ledger.jsonl` 保留 4 条通用样例（PIT-001/PIT-002/CASE-001/REUSE-001），用于新工程开箱自检。

## 二、快速开始（三步）

```bash
# 1. 技能装到全局（Claude Code）
#    Windows: 把 standalone-project-scaffolder 复制到 %USERPROFILE%\.claude\skills\
#    macOS/Linux: 复制到 ~/.claude/skills/

# 2. 打一个新工程（standard = 长期维护，推荐）
python <套件目录>/standalone-project-scaffolder/scripts/scaffold_project.py \
  --mode standard --target "D:/Projects/MyProject" --name MyProject \
  --source-engine "<套件目录>/engine"

# 3. 新工程自检
cd "D:/Projects/MyProject" && python -m pytest tests/unit
```

`--source-engine` 也可省略：脚本会依次尝试环境变量 `FRAMEWORK_ENGINE_ROOT`、技能目录下的 `engine/`、技能目录的同级 `engine/`，以及逐级向上查找 `tools/dev/init_workspace.py`。把技能和 engine 放成同级目录即可全自动定位。

## 三、三档模式

| 模式 | 适用 | 产出 |
|---|---|---|
| `minimal` | 一次性脚本/分析 | spec/TODO/README/工作区/RISK_TIERS.md，无引擎、无台账、无单测 |
| `standard`（默认） | 长期维护项目 | 完整引擎 + 单测 + 台账 + 种子索引，不复制 .agents 技能包 |
| `full` | 客户交付/团队协作 | 标准版 + `.agents/skills/` 技能包 |

先看计划不落盘：加 `--dry-run`。目标目录非空默认拒跑，确认覆盖加 `--force`。

## 四、打桩后的自检（应全绿）

```bash
python -m pytest tests/unit
python tools/dev/reference_cli.py validate
python tools/dev/ledger_cli.py validate
python tools/dev/skill_cli.py validate
```

本包在 Windows + Python 3.14 实测：standard / full 打桩后 `91 passed`，三条 validate 均退出码 0，`doctor.py` 无漂移。

1.3.0 新增的体检与宿主接线（可选）：

```bash
python tools/dev/doctor.py                  # 只读漂移检测，只提示不覆盖
python tools/dev/doctor.py --strict         # 有漂移时退出码 1，供 CI
python tools/dev/enable_hooks.py --mode audit   # 审计型钩子，恒返回 0
python tools/dev/enable_hooks.py --mode off
```

## 五、已知说明

1. **Windows 大小写不敏感**：`spec.md` 与 `SPEC.md` 在 NTFS 上是同一文件。治理编译器以 `governance/CONSTITUTION.md` 为宪法真源，`spec.md` 为业务规格，`SPEC.md` 仅作兼容别名，详见 `references/docs/adr/0002-*`。
2. **归档文档**：`references/docs/archive/` 是历史版本存档，其中提到的 `.bat` 启动器在本版已移除，以 CLI 为准。
3. **依赖**：`requirements.txt` 为 pydantic / pyyaml / pytest；单测涉及的数据校验工具另需 `pandas`。
4. **测试夹具**：单测中保留一个格式合法但内容虚构的 `sk-` 字符串，用于验证明文密钥扫描规则，不是真实密钥。

## 六、隐私说明

分发前已做定向脱敏：作者本机绝对路径、个人代号、私有配置品牌名、真实运行日志与工作区数据全部移除或替换；`ledger`/`storage`/`workspace` 的数据层已清空，仅保留结构与通用样例。包内不含任何个人身份信息、密钥或客户数据。
