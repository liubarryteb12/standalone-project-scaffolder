"""
宿主钩子接线 (tools/dev/enable_hooks.py)

显式开关，默认不启用。只写入审计型 PostToolUse 钩子（恒返回 0，仅记录不阻断），
避免跨平台 shell 差异把 Agent 卡死。强阻断纪律交给 pytest 与 CI。

用法：
  python tools/dev/enable_hooks.py --mode audit
  python tools/dev/enable_hooks.py --mode off
  python tools/dev/enable_hooks.py --mode audit --dry-run
"""
import argparse
import json
import os
import sys

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SETTINGS_PATH = os.path.join(PROJECT_ROOT, ".claude", "settings.json")
HOOK_COMMAND = "python tools/dev/claude_audit_hook.py"


def load_settings(path):
    if not os.path.isfile(path):
        return {}
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        return data if isinstance(data, dict) else {}
    except Exception as exc:
        print(f"[Error] 现有 settings.json 无法解析，拒绝覆盖：{exc}")
        sys.exit(2)


def is_ours(entry):
    for hook in entry.get("hooks", []):
        if HOOK_COMMAND in str(hook.get("command", "")):
            return True
    return False


def apply_mode(settings, mode):
    hooks = settings.setdefault("hooks", {})
    post = hooks.setdefault("PostToolUse", [])
    if not isinstance(post, list):
        print("[Error] hooks.PostToolUse 不是数组，拒绝改写。")
        sys.exit(2)

    hooks["PostToolUse"] = [entry for entry in post if not is_ours(entry)]
    if mode == "audit":
        hooks["PostToolUse"].append({
            "matcher": "*",
            "hooks": [{"type": "command", "command": HOOK_COMMAND}],
        })
    if not hooks["PostToolUse"]:
        del hooks["PostToolUse"]
    if not hooks:
        settings.pop("hooks", None)
    return settings


def main():
    parser = argparse.ArgumentParser(description="接入或移除审计型 Claude Code 钩子")
    parser.add_argument("--mode", choices=("audit", "off"), default="audit")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    settings = load_settings(SETTINGS_PATH)
    updated = apply_mode(settings, args.mode)
    rendered = json.dumps(updated, ensure_ascii=False, indent=2)

    if args.dry_run:
        print(f"[dry-run] 将写入 {SETTINGS_PATH}:")
        print(rendered)
        return 0

    os.makedirs(os.path.dirname(SETTINGS_PATH), exist_ok=True)
    with open(SETTINGS_PATH, "w", encoding="utf-8") as fh:
        fh.write(rendered + "\n")
    print(f"[OK] 已写入 {SETTINGS_PATH}（mode={args.mode}）")
    print("     审计日志: storage/logs/claude_hook_audit.jsonl")
    return 0


if __name__ == "__main__":
    sys.exit(main())
