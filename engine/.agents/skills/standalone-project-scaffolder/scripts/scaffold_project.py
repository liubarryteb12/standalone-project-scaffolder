#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""scaffold_project.py - 独立工程打桩执行助手（三档模式）

三档模式：
  minimal  : 一次性脚本/分析。无引擎、无台账、无单测，只留 spec/TODO/工作区/风险分级。
  standard : 长期维护项目（默认）。引擎 + 单测 + 台账，不复制 .agents 技能包。
  full     : 客户交付/团队协作。全量复制，含 .agents 技能包。

底座脚本通过 --source-engine 或环境变量 FRAMEWORK_ENGINE_ROOT 指定，找不到时按已知位置回退。
"""

import argparse
import datetime
import hashlib
import json
import os
import shutil
import subprocess
import sys

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESOURCES_DIR = os.path.join(SKILL_DIR, "resources")
SKILL_VERSION = "1.3.0"
MODES = ("minimal", "standard", "full")

# 框架托管文件：doctor 只对这些文件做漂移检测，用户资产（spec/TODO/references/ledger/workspace）不纳入。
MANAGED_DIRS = ("core", "schemas", "hooks", "governance", "tools", "tests")
MANAGED_FILES = (
    "AGENT.md", "AGENTS.md", "CLAUDE.md", "CODING_STANDARDS.md", "GLOSSARY.md",
    "SCOPE.md", "LICENSES.md", "PROJECT_SPEC_AND_INDEXING_GUIDE.md",
    "MIGRATION.md", "SPEC_TEMPLATE.md", "RISK_TIERS.md", ".gitattributes",
    "run_goal.py", "run_order_easy.py", "requirements.txt",
)

# 各模式需要裁掉的目录（相对目标根）。裁剪只发生在刚打桩出来的空目录/引擎副本上。
PRUNE_PLAN = {
    "minimal": [
        "core", "schemas", "hooks", "governance", "tools", "tests",
        "ledger", "storage", ".agents",
        "references/snippets", "references/projects", "workspace/references_db",
    ],
    "standard": [".agents"],
    "full": [],
}

MINIMAL_SPEC = """# 需求规格 (spec.md) - {name}

> 精简模式：一次性脚本/分析项目。风险分级见 RISK_TIERS.md。

## 1. 目标
- 一句话：这个脚本要解决什么问题。

## 2. 输入与输出
- 输入：
- 输出：

## 3. 验收标准（必须可执行）
- 当前会红的命令：
  ```bash
  # 例如：python script.py --dry-run
  ```
- 变绿条件：Exit code 0 且输出符合预期。

## 4. 范围外（本次明确不做）
-

## 5. 风险等级
- [ ] L0  [ ] L1  [ ] L2
"""

MINIMAL_TODO = """# 推进清单 - {name}

- [ ] step-01: <第一个可验证动作>
  - 怎么算成功: <一条机器可执行命令>
- [ ] step-02: <下一个动作>
  - 怎么算成功: <一条机器可执行命令>
"""

MINIMAL_AGENT = """# 项目约定 - {name}

- 开工前读 `spec.md` 与 `RISK_TIERS.md`，先给任务定级。
- L0（可逆小事）直接做；L1 走「三问 + 一条当前会红的命令」；L2 另加备份验证与明确确认。
- 脚本与临时文件放在 `workspace/runs/` 下，不污染 `workspace/01_收件箱_放客户文件/`。
- 交付前跑 `spec.md` 里绑定的验收命令，Exit code 0 才算完成。
- 交付说明用三句白话讲清：改了什么、测了什么、什么没测。
"""

MINIMAL_README = """# {name}

精简模式工程（一次性脚本/分析）。

- `spec.md`：目标、输入输出、验收命令、范围外
- `TODO.md`：推进清单
- `RISK_TIERS.md`：任务风险分级（L0/L1/L2）
- `workspace/`：输入/工作/输出三区
- `references/`：本项目专有规范

无引擎、无台账、无单测。需要升级为长期项目时，用 standard 模式重新打桩。
"""

RISK_SECTION = """
## 风险分级（开工前必读）

本项目按 `RISK_TIERS.md` 分流：
- **L0** 可逆小事：直接做，不入账；
- **L1** 常规改动：入账 + 三问 + 一条当前会红的命令 + 双轴审查；
- **L2** 不可逆/高爆炸半径：另加备份、副本恢复验证、回滚方案与明确确认。

定级拿不准时按高一级处理。
"""


def engine_candidates(explicit=None):
    roots = []
    if explicit:
        roots.append(explicit)
    env_root = os.environ.get("FRAMEWORK_ENGINE_ROOT")
    if env_root:
        roots.append(env_root)
    # 便携副本：与 skill 同级放一个 engine/ 目录即可脱离母工程
    roots.append(os.path.join(SKILL_DIR, "engine"))
    # 便携布局：技能目录的同级 engine/
    roots.append(os.path.join(SKILL_DIR, "..", "engine"))
    # 兜底：从技能目录逐级向上找含 tools/dev/init_workspace.py 的根
    cur = SKILL_DIR
    while True:
        roots.append(cur)
        parent = os.path.dirname(cur)
        if parent == cur:
            break
        cur = parent
    return roots


def find_engine(explicit=None):
    for root in engine_candidates(explicit):
        script = os.path.join(root, "tools", "dev", "init_workspace.py")
        if os.path.isfile(script):
            return os.path.abspath(root), script
    return None, None


def engine_version(root, script):
    try:
        res = subprocess.run(
            ["git", "-C", root, "rev-parse", "--short", "HEAD"],
            capture_output=True, text=True, timeout=10,
        )
        if res.returncode == 0 and res.stdout.strip():
            return res.stdout.strip()
    except Exception:
        pass
    stamp = datetime.datetime.fromtimestamp(os.path.getmtime(script))
    return "mtime:" + stamp.strftime("%Y%m%d%H%M%S")


ROUTER_STARTER = """version: "1.0.0"
# 新项目暂无路由。按需追加 routes 后运行：
#   python tools/dev/reference_cli.py validate
routes: []
"""


def ensure_router_starter(target):
    path = os.path.join(target, "ROUTER.yaml")
    if os.path.isfile(path):
        return False
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(ROUTER_STARTER)
    return True


def repair_engine_copy(target, engine_root):
    """补齐 init_workspace.py 的 --standalone 漏拷项。

    底座只复制 tools/dev，但 core/tool_executor.py 依赖 tools/examples；
    且从不复制 storage 包，而 hooks/audit_hook.py 依赖 storage.audit_logger。
    漏拷会让新工程 pytest 直接 ImportError。
    """
    copied = []

    tools_src = os.path.join(engine_root, "tools")
    if os.path.isdir(tools_src):
        shutil.copytree(
            tools_src,
            os.path.join(target, "tools"),
            dirs_exist_ok=True,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"),
        )
        copied.append("tools/ (完整包)")

    storage_dst = os.path.join(target, "storage")
    os.makedirs(storage_dst, exist_ok=True)
    for filename in ("__init__.py", "audit_logger.py"):
        src = os.path.join(engine_root, "storage", filename)
        if os.path.isfile(src):
            shutil.copy2(src, os.path.join(storage_dst, filename))
            copied.append(f"storage/{filename}")

    # 底座 init 未复制的根级规约与接单外壳（缺失会让新工程自检报缺板块）
    for filename in ("MIGRATION.md", "SPEC_TEMPLATE.md", "run_order_easy.py"):
        src = os.path.join(engine_root, filename)
        if os.path.isfile(src) and not os.path.exists(os.path.join(target, filename)):
            shutil.copy2(src, os.path.join(target, filename))
            copied.append(filename)

    ws_readme = os.path.join(engine_root, "workspace", "README.md")
    if os.path.isfile(ws_readme):
        dst = os.path.join(target, "workspace", "README.md")
        if not os.path.exists(dst):
            shutil.copy2(ws_readme, dst)
            copied.append("workspace/README.md")

    # 种子资产：让新工程开箱即通过自检（引用索引、路由表、知识台账样例）
    ref_src = os.path.join(engine_root, "references")
    if os.path.isdir(ref_src):
        shutil.copytree(
            ref_src,
            os.path.join(target, "references"),
            dirs_exist_ok=True,
            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"),
        )
        copied.append("references/ (种子索引)")

    router_src = os.path.join(engine_root, "ROUTER.yaml")
    if os.path.isfile(router_src):
        shutil.copy2(router_src, os.path.join(target, "ROUTER.yaml"))
        copied.append("ROUTER.yaml (示例路由)")

    ledger_src = os.path.join(engine_root, "ledger", "knowledge_ledger.jsonl")
    if os.path.isfile(ledger_src):
        dst = os.path.join(target, "ledger", "knowledge_ledger.jsonl")
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copy2(ledger_src, dst)
        copied.append("ledger/knowledge_ledger.jsonl (样例)")

    return copied


def prune(target, rels):
    removed = []
    for rel in rels:
        path = os.path.join(target, *rel.split("/"))
        if os.path.isdir(path):
            shutil.rmtree(path)
            removed.append(rel + "/")
        elif os.path.isfile(path):
            os.remove(path)
            removed.append(rel)
    return removed


def write_minimal_overrides(target, name):
    files = {
        "spec.md": MINIMAL_SPEC,
        "TODO.md": MINIMAL_TODO,
        "CLAUDE.md": MINIMAL_AGENT,
        "AGENTS.md": MINIMAL_AGENT,
        "README.md": MINIMAL_README,
    }
    for filename, template in files.items():
        with open(os.path.join(target, filename), "w", encoding="utf-8") as fh:
            fh.write(template.format(name=name))


def append_risk_section(target):
    for filename in ("CLAUDE.md", "AGENTS.md"):
        path = os.path.join(target, filename)
        if not os.path.isfile(path):
            continue
        with open(path, encoding="utf-8") as fh:
            text = fh.read()
        if "RISK_TIERS.md" in text:
            continue
        with open(path, "a", encoding="utf-8") as fh:
            fh.write(RISK_SECTION)


def write_meta(target, args, engine_root, engine_script, removed, repaired):
    meta = {
        "tool": "standalone-project-scaffolder",
        "skill_version": SKILL_VERSION,
        "mode": args.mode,
        "project": args.name,
        "type": args.type,
        "engine_root": engine_root,
        "engine_version": engine_version(engine_root, engine_script),
        "pruned": removed,
        "repaired": repaired,
        "created_at": datetime.datetime.now().isoformat(timespec="seconds"),
    }
    with open(os.path.join(target, ".scaffold_meta.json"), "w", encoding="utf-8") as fh:
        json.dump(meta, fh, ensure_ascii=False, indent=2)
    return meta


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def write_manifest(target, meta):
    """记录框架托管文件的哈希，供 tools/dev/doctor.py 做只读漂移检测。"""
    files = {}
    for rel_dir in MANAGED_DIRS:
        base = os.path.join(target, rel_dir)
        if not os.path.isdir(base):
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = [d for d in dirnames if d != "__pycache__"]
            for filename in filenames:
                if filename.endswith((".pyc", ".pyo")):
                    continue
                full = os.path.join(dirpath, filename)
                rel = os.path.relpath(full, target).replace(os.sep, "/")
                files[rel] = sha256_file(full)
    for rel in MANAGED_FILES:
        full = os.path.join(target, *rel.split("/"))
        if os.path.isfile(full):
            files[rel] = sha256_file(full)
    manifest = {
        "tool": meta["tool"],
        "skill_version": meta["skill_version"],
        "mode": meta["mode"],
        "engine_version": meta["engine_version"],
        "created_at": meta["created_at"],
        "files": dict(sorted(files.items())),
    }
    path = os.path.join(target, ".scaffold_manifest.json")
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=2)
    return path, len(files)


def main():
    parser = argparse.ArgumentParser(description="独立项目打桩执行助手（三档模式）")
    parser.add_argument("--target", "-t", required=True, help="目标工程绝对路径")
    parser.add_argument("--name", "-n", default="New_Project", help="项目英文名称")
    parser.add_argument("--mode", "-m", choices=MODES, default="standard",
                        help="minimal=一次性脚本 / standard=长期维护(默认) / full=客户交付")
    parser.add_argument("--type", default="general", help="业务类型 (general, devops, data ...)")
    parser.add_argument("--source-engine", "-e", default=None,
                        help="母工程底座目录（覆盖 FRAMEWORK_ENGINE_ROOT）")
    parser.add_argument("--force", "-f", action="store_true", help="目标目录非空时仍执行（会裁剪目录）")
    parser.add_argument("--dry-run", action="store_true", help="只打印计划，不落盘")
    parser.add_argument("--no-verify", action="store_true", help="跳过打桩后的 pytest 自检")
    args = parser.parse_args()

    target = os.path.abspath(args.target)
    engine_root, engine_script = find_engine(args.source_engine)
    if not engine_script:
        print("[Error] 未找到底座脚本 init_workspace.py。")
        print("  请用 --source-engine <母工程根目录> 或设置环境变量 FRAMEWORK_ENGINE_ROOT。")
        print("  已尝试：")
        for root in engine_candidates(args.source_engine):
            print(f"    - {root}")
        sys.exit(1)

    if os.path.isdir(target) and os.listdir(target) and not args.force:
        print(f"[Error] 目标目录非空，为保护已有内容拒绝执行：{target}")
        print("  确认要裁剪/覆盖请加 --force。")
        sys.exit(2)

    standalone = args.mode != "minimal"
    print(f"[*] 模式: {args.mode}")
    print(f"[*] 底座: {engine_script}  ({engine_version(engine_root, engine_script)})")
    print(f"[*] 目标: {target}")

    if args.dry_run:
        print("[dry-run] 计划执行：")
        print(f"  1. init_workspace.py --target {target} --name {args.name}"
              + (" --standalone" if standalone else ""))
        print(f"  2. 裁剪: {PRUNE_PLAN[args.mode] or '无'}")
        print("  3. 写入 RISK_TIERS.md、.scaffold_meta.json 与 .scaffold_manifest.json")
        if args.mode == "minimal":
            print("  4. 覆盖 spec.md / TODO.md / CLAUDE.md / AGENTS.md / README.md 为精简版")
        return

    cmd = [sys.executable, engine_script, "--target", target, "--name", args.name, "--type", args.type]
    if standalone:
        cmd.append("--standalone")
    res = subprocess.run(cmd)
    if res.returncode != 0:
        print(f"[Error] 底座脚本失败，退出码 {res.returncode}")
        sys.exit(res.returncode)

    repaired = []
    if standalone:
        repaired = repair_engine_copy(target, engine_root)
        if ensure_router_starter(target):
            repaired.append("ROUTER.yaml (空路由起步)")
    removed = prune(target, PRUNE_PLAN[args.mode])

    risk_src = os.path.join(RESOURCES_DIR, "RISK_TIERS.md")
    if not os.path.isfile(risk_src):
        print(f"[Error] 缺少风险分级模板：{risk_src}")
        sys.exit(1)
    shutil.copy2(risk_src, os.path.join(target, "RISK_TIERS.md"))

    if args.mode == "minimal":
        write_minimal_overrides(target, args.name)
    else:
        append_risk_section(target)

    meta = write_meta(target, args, engine_root, engine_script, removed, repaired)
    manifest_path, manifest_count = write_manifest(target, meta)

    if standalone and not args.no_verify:
        tests_dir = os.path.join(target, "tests", "unit")
        if os.path.isdir(tests_dir):
            print("[*] 运行 pytest tests/unit ...")
            check = subprocess.run([sys.executable, "-m", "pytest", "tests/unit", "-q"], cwd=target)
            if check.returncode != 0:
                print("[Warn] 新工程自检未通过，请先排查再交付。")

    print("\n[OK] 打桩完成")
    print(f"  模式: {meta['mode']}   引擎: {meta['engine_version']}")
    print(f"  裁剪: {', '.join(removed) if removed else '无'}")
    print(f"  补齐: {', '.join(repaired) if repaired else '无'}")
    print(f"  风险分级: {os.path.join(target, 'RISK_TIERS.md')}")
    print(f"  打桩记录: {os.path.join(target, '.scaffold_meta.json')}")
    print(f"  漂移清单: {manifest_path}（{manifest_count} 个托管文件）")
    print(f"  框架体检: cd \"{target}\" && python tools/dev/doctor.py")


if __name__ == "__main__":
    main()
