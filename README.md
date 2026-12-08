# standalone-project-scaffolder

[![CI](https://github.com/liubarryteb12/standalone-project-scaffolder/actions/workflows/ci.yml/badge.svg)](https://github.com/liubarryteb12/standalone-project-scaffolder/actions/workflows/ci.yml)

给 AI Agent 用的独立项目脚手架：一条命令生成一个自带调度引擎、规范索引、双级台账与全套单测的工程仓库，并附一套可复制的治理规约与提示词。

版本：**1.3.0**（技能与便携底座一体，不依赖任何本机母工程路径）。

1.3.0 新增：通用化的 spec/TODO 模板、`.scaffold_manifest.json` 与 `doctor.py` 漂移体检、审计型 Claude Code 钩子开关、CLI 的 UTF-8 输出保护、`.gitattributes` 换行统一。

## 包里有什么

```
standalone-project-scaffolder/   # 技能本体，放到 Agent 的技能目录即可被识别
├── SKILL.md
├── resources/                   # 使用教程、提示词套件、入职令、规约模板、风险分级
└── scripts/scaffold_project.py  # 打桩脚本（minimal / standard / full）
engine/                          # 生成器底座，打桩时被复制到新工程
├── core/ schemas/ hooks/ governance/ tools/ tests/ skills/ project_skills/
├── references/                  # 规范索引 + 示例规约 + 片段
├── ledger/                      # 空台账 + 4 条通用样例
├── storage/ workspace/          # 仅代码与空骨架
└── AGENT.md CODING_STANDARDS.md SPEC_TEMPLATE.md ROUTER.yaml ...
INSTALL.md                       # 安装与自检说明
```

底座是「生成器」而不是业务项目：台账、日志、工作区均为空骨架，新工程开箱自检即全绿。

## 安装

把 `standalone-project-scaffolder/` 复制到对应 Agent 的全局技能目录，并把 `engine/` 放在技能目录内或与其同级：

| Agent | 全局技能目录 |
|---|---|
| Claude Code | `~/.claude/skills/` |
| Codex | `~/.codex/skills/` |
| Gemini | `~/.gemini/config/skills/` |

脚本按以下顺序定位底座：`--source-engine` → `FRAMEWORK_ENGINE_ROOT` → 技能目录内 `engine/` → 同级 `engine/` → 逐级向上查找含 `tools/dev/init_workspace.py` 的根。把 `engine/` 放进技能目录最省心。

## 快速开始

```bash
python standalone-project-scaffolder/scripts/scaffold_project.py \
  --target "D:/Projects/MyProject" --name MyProject --mode standard
```

打桩后会自动跑 `pytest tests/unit`。手动复核：

```bash
cd "D:/Projects/MyProject"
python -m pytest tests/unit
python tools/dev/reference_cli.py validate
python tools/dev/ledger_cli.py validate
python tools/dev/skill_cli.py validate
```

体检与宿主接线：

```bash
python tools/dev/doctor.py                  # 只读漂移检测，默认只提示
python tools/dev/doctor.py --strict         # 有漂移时退出码 1，供 CI 用
python tools/dev/enable_hooks.py --mode audit   # 审计钩子，恒返回 0
python tools/dev/enable_hooks.py --mode off
```

Windows + Python 3.14 实测：`standard` / `full` 打桩后 `91 passed`，三条 validate 均退出码 0，doctor 无漂移。

## 三档模式

| 模式 | 适用 | 产出 |
|---|---|---|
| `minimal` | 一次性脚本 / 分析 | spec、TODO、README、三区工作区、RISK_TIERS.md；无引擎、无台账、无单测 |
| `standard`（默认） | 长期维护项目 | 完整引擎 + 单测 + 双级台账 + 种子索引，不复制 `.agents` 技能包 |
| `full` | 客户交付 / 多人协作 | 标准版 + `.agents/skills/` 技能包 |

先看计划不落盘加 `--dry-run`；目标目录非空默认拒跑，确认覆盖加 `--force`。

## 技能能做什么

- 一键打桩三档工程，自动补齐底座 `--standalone` 漏拷的包与根级规约；
- 按 `RISK_TIERS.md` 给任务定级（L0 直接做 / L1 三问 + 红命令 + 双轴审查 / L2 追加备份与回滚）；
- 项目专有规范登记进 `references/INDEX.yaml`，Agent 用 `reference_cli.py find-for-task` 按需挂载；
- 大方向与细节优化分登记到 `ledger/milestones` 与 `ledger/tasks`，验收命令绑定实测结果；
- 规格六段模板 → 垂直切片票据 → 红绿循环 → Standards / Spec 双轴审查 → 证据归档。

## 说明

1. Windows 大小写不敏感：`spec.md` 与 `SPEC.md` 在 NTFS 上是同一文件，`governance/CONSTITUTION.md` 为宪法真源。
2. 单测夹具里保留一个格式合法但内容虚构的 `sk-` 字符串，用于验证明文密钥扫描规则，不是真实密钥。
3. `references/docs/archive/` 是历史归档，提到的 `.bat` 启动器已移除，以 CLI 为准。
4. 依赖：`pydantic`、`pyyaml`、`pytest`；数据校验相关单测另需 `pandas`。

## 许可

本仓库以 [MIT](LICENSE) 发布，可自由使用、修改、再分发与商用，保留版权声明即可。打桩生成的新项目不自动继承任何许可证，由项目所有者自行决定。

依赖与参考资产的第三方许可见 [engine/LICENSES.md](engine/LICENSES.md)：核心代码自研，第三方依赖均为 MIT / BSD / Apache 等宽松许可；`stop-wishing` 的 AGPL 规约思想按洁净室方式独立重构，未嵌入其源码，不构成传染。