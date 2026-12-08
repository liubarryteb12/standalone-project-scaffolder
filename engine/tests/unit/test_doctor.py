"""doctor 漂移检测与审计钩子的最小回归测试。"""
import hashlib
import json
import os
import subprocess
import sys

from tools.dev import doctor

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def _sha(path):
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        digest.update(fh.read())
    return digest.hexdigest()


def _make_project(tmp_path, content="v1"):
    root = tmp_path / "proj"
    root.mkdir()
    target = root / "a.txt"
    target.write_text(content, encoding="utf-8")
    manifest = {
        "tool": "standalone-project-scaffolder",
        "skill_version": "1.3.0",
        "mode": "standard",
        "created_at": "2026-12-08T00:00:00",
        "files": {"a.txt": _sha(str(target))},
    }
    (root / ".scaffold_manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False), encoding="utf-8"
    )
    return root


def test_doctor_clean(tmp_path):
    result = doctor.check(str(_make_project(tmp_path)))
    assert result["status"] == "clean"
    assert result["checked"] == 1


def test_doctor_detects_modification(tmp_path):
    root = _make_project(tmp_path)
    (root / "a.txt").write_text("v2", encoding="utf-8")
    result = doctor.check(str(root))
    assert result["status"] == "drift"
    assert result["modified"] == ["a.txt"]


def test_doctor_detects_missing_file(tmp_path):
    root = _make_project(tmp_path)
    (root / "a.txt").unlink()
    result = doctor.check(str(root))
    assert result["status"] == "drift"
    assert result["missing"] == ["a.txt"]


def test_doctor_without_manifest(tmp_path):
    root = tmp_path / "bare"
    root.mkdir()
    assert doctor.check(str(root))["status"] == "no-manifest"


def test_audit_hook_always_exits_zero():
    hook = os.path.join(PROJECT_ROOT, "tools", "dev", "claude_audit_hook.py")
    proc = subprocess.run(
        [sys.executable, hook],
        input='{"hook_event_name": "PostToolUse", "tool_name": "Bash"}',
        capture_output=True,
        text=True, encoding="utf-8", errors="replace",
    )
    assert proc.returncode == 0
