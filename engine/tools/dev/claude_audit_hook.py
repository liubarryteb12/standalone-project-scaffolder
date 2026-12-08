"""
Claude Code 审计钩子 (tools/dev/claude_audit_hook.py)

PostToolUse 只读审计：把工具调用摘要追加到 storage/logs/claude_hook_audit.jsonl。
任何异常都吞掉并返回 0，绝不阻断 Agent 正常执行。
"""
import datetime
import json
import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LOG_PATH = os.path.join(PROJECT_ROOT, "storage", "logs", "claude_hook_audit.jsonl")


def main():
    try:
        raw = sys.stdin.read()
        payload = json.loads(raw) if raw.strip() else {}
    except Exception:
        payload = {}

    try:
        os.makedirs(os.path.dirname(LOG_PATH), exist_ok=True)
        entry = {
            "ts": datetime.datetime.now().isoformat(timespec="seconds"),
            "event": payload.get("hook_event_name", "PostToolUse"),
            "tool": payload.get("tool_name"),
            "session": payload.get("session_id"),
            "cwd": payload.get("cwd"),
        }
        with open(LOG_PATH, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    except Exception:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())
