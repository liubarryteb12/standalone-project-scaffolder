"""
验收标准台账 CLI 工具 (tools/dev/ledger_cli.py)
用于登记与核验项目的大方向里程碑台账 (milestones) 与小任务台账 (tasks)。
每条记录必须绑定机器验收标准，未登记不许开工，验证通过方可关闭。
用法示例：
  python tools/dev/ledger_cli.py add-milestone --title "迁移到新调度引擎" --reason "旧引擎无法断点续跑" --acceptance "pytest tests/unit" --scope "core/"
  python tools/dev/ledger_cli.py add-task --title "优化报表渲染速度" --reason "渲染超 30 秒" --acceptance "python -c \"assert True\"" --scope "tools/reporting/"
  python tools/dev/ledger_cli.py verify --id T-20261115-001
  python tools/dev/ledger_cli.py list --type task
  python tools/dev/ledger_cli.py validate
"""
import os
import sys
import json
import argparse
import subprocess
from datetime import datetime

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

LEDGER_DIR = os.path.join(PROJECT_ROOT, "ledger")
MILESTONE_FILE = os.path.join(LEDGER_DIR, "milestones", "entries.jsonl")
TASK_FILE = os.path.join(LEDGER_DIR, "tasks", "entries.jsonl")

VALID_STATUSES = ["registered", "verified", "rejected"]


def _ensure_ledger_dirs():
    os.makedirs(os.path.dirname(MILESTONE_FILE), exist_ok=True)
    os.makedirs(os.path.dirname(TASK_FILE), exist_ok=True)


def _read_entries(path):
    if not os.path.exists(path):
        return []
    entries = []
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                entries.append(json.loads(line))
    return entries


def _next_id(entries, prefix):
    today = datetime.now().strftime("%Y%m%d")
    same_day = [e for e in entries if e.get("id", "").startswith(f"{prefix}-{today}")]
    seq = len(same_day) + 1
    return f"{prefix}-{today}-{seq:03d}"


def _append_entry(path, entry):
    _ensure_ledger_dirs()
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(entry, ensure_ascii=False) + "\n")


def _rewrite_entries(path, entries):
    _ensure_ledger_dirs()
    with open(path, "w", encoding="utf-8") as f:
        for e in entries:
            f.write(json.dumps(e, ensure_ascii=False) + "\n")


def _add_entry(kind, args):
    entries_path = MILESTONE_FILE if kind == "milestone" else TASK_FILE
    prefix = "M" if kind == "milestone" else "T"
    entries = _read_entries(entries_path)
    entry_id = _next_id(entries, prefix)
    entry = {
        "id": entry_id,
        "type": kind,
        "date": datetime.now().strftime("%Y-%m-%d"),
        "title": args.title,
        "reason": args.reason,
        "scope": args.scope,
        "acceptance": {
            "command": args.acceptance,
            "expected": "Exit code 0",
        },
        "related_refs": args.refs or [],
        "status": "registered",
        "verification_log": [],
    }
    if kind == "milestone":
        entry["impact"] = args.impact
    _append_entry(entries_path, entry)
    print(f"✅ 已登记 {kind} 台账记录: {entry_id}")
    print(f"   标题: {args.title}")
    print(f"   验收命令: {args.acceptance}")
    print(f"   状态: registered (待验证)")


def _verify_entry(entry_id):
    entries_m = _read_entries(MILESTONE_FILE)
    entries_t = _read_entries(TASK_FILE)
    for entries, path in [(entries_m, MILESTONE_FILE), (entries_t, TASK_FILE)]:
        for entry in entries:
            if entry.get("id") == entry_id:
                cmd = entry.get("acceptance", {}).get("command")
                if not cmd:
                    print(f"❌ {entry_id} 缺少验收命令，无法验证")
                    return 1
                print(f"[*] 执行验收命令: {cmd}")
                result = subprocess.run(cmd, shell=True)
                log = {
                    "timestamp": datetime.now().isoformat(timespec="seconds"),
                    "command": cmd,
                    "exit_code": result.returncode,
                    "passed": result.returncode == 0,
                }
                entry["verification_log"].append(log)
                if result.returncode == 0:
                    entry["status"] = "verified"
                    _rewrite_entries(path, entries)
                    print(f"✅ {entry_id} 验收通过，状态已更新为 verified")
                    return 0
                entry["status"] = "rejected"
                _rewrite_entries(path, entries)
                print(f"❌ {entry_id} 验收失败 (exit={result.returncode})，状态已更新为 rejected")
                return 1
    print(f"❌ 未找到台账记录: {entry_id}")
    return 1


def _list_entries(kind=None, status=None):
    for label, path in [("MILESTONE", MILESTONE_FILE), ("TASK", TASK_FILE)]:
        if kind and ((kind == "milestone") != (label == "MILESTONE")):
            continue
        entries = _read_entries(path)
        if status:
            entries = [e for e in entries if e.get("status") == status]
        print(f"\n📋 【{label} 台账】({len(entries)} 条):")
        print("-" * 64)
        for e in entries:
            print(f"- [{e['id']}] {e['title']}")
            print(f"  日期: {e['date']} | 状态: {e['status']} | 范围: {e.get('scope', '-')}")
            if e.get("type") == "milestone":
                print(f"  影响面: {e.get('impact', '-')}")
            print(f"  验收: {e['acceptance']['command']}")
            log_count = len(e.get("verification_log", []))
            print(f"  验证记录: {log_count} 次\n")


def _validate():
    issues = []
    for label, path in [("MILESTONE", MILESTONE_FILE), ("TASK", TASK_FILE)]:
        if not os.path.exists(path):
            continue
        for entry in _read_entries(path):
            entry_id = entry.get("id", "<missing-id>")
            if not entry.get("acceptance", {}).get("command"):
                issues.append(f"{entry_id}: 缺少验收命令")
            if entry.get("status") not in VALID_STATUSES:
                issues.append(f"{entry_id}: 非法状态 {entry.get('status')}")
    if issues:
        print("❌ 台账校验发现问题:")
        for issue in issues:
            print(f"  - {issue}")
        return 1
    print("✅ 台账校验通过：所有记录均含验收命令且状态合法。")
    return 0


def main():
    parser = argparse.ArgumentParser(description="验收标准台账 CLI")
    subparsers = parser.add_subparsers(dest="command", help="子命令")

    p_m = subparsers.add_parser("add-milestone", help="登记大方向/里程碑台账")
    p_m.add_argument("--title", required=True, help="里程碑标题")
    p_m.add_argument("--reason", required=True, help="变更理由")
    p_m.add_argument("--acceptance", required=True, help="验收命令 (Exit code 0 准入)")
    p_m.add_argument("--scope", default="project-wide", help="影响范围")
    p_m.add_argument("--impact", default="框架级调整", help="影响面描述")
    p_m.add_argument("--refs", nargs="*", default=[], help="关联 references/INDEX.yaml 规范 ID")

    p_t = subparsers.add_parser("add-task", help="登记小任务/细节优化台账")
    p_t.add_argument("--title", required=True, help="任务标题")
    p_t.add_argument("--reason", required=True, help="任务理由")
    p_t.add_argument("--acceptance", required=True, help="验收命令 (Exit code 0 准入)")
    p_t.add_argument("--scope", default="-", help="影响范围")
    p_t.add_argument("--refs", nargs="*", default=[], help="关联 references/INDEX.yaml 规范 ID")

    p_v = subparsers.add_parser("verify", help="执行指定记录的验收命令并回写状态")
    p_v.add_argument("--id", required=True, help="台账记录 ID (如 T-20261115-001)")

    p_l = subparsers.add_parser("list", help="列出台账记录")
    p_l.add_argument("--type", choices=["milestone", "task"], help="按类型过滤")
    p_l.add_argument("--status", choices=VALID_STATUSES, help="按状态过滤")

    subparsers.add_parser("validate", help="校验台账完整性 (验收命令与状态合法性)")

    args = parser.parse_args()

    if args.command == "add-milestone":
        _add_entry("milestone", args)
    elif args.command == "add-task":
        _add_entry("task", args)
    elif args.command == "verify":
        sys.exit(_verify_entry(args.id))
    elif args.command == "list":
        _list_entries(kind=args.type, status=args.status)
    elif args.command == "validate":
        sys.exit(_validate())
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
