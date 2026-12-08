"""ledger_cli 单元测试：验证台账登记、验收状态流转与完整性校验"""
import os
import sys
import json
import subprocess

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))) + "/tools/dev")

import ledger_cli


def test_add_and_verify_task(tmp_path, monkeypatch):
    monkeypatch.setattr(ledger_cli, "TASK_FILE", str(tmp_path / "tasks" / "entries.jsonl"))
    monkeypatch.setattr(ledger_cli, "MILESTONE_FILE", str(tmp_path / "milestones" / "entries.jsonl"))

    args = argparse_stub(title="优化渲染", reason="超时", acceptance="python -c \"import sys; sys.exit(0)\"", scope="tools/")
    ledger_cli._add_entry("task", args)
    entries = ledger_cli._read_entries(ledger_cli.TASK_FILE)
    assert len(entries) == 1
    assert entries[0]["status"] == "registered"
    assert entries[0]["id"].startswith("T-")

    ret = ledger_cli._verify_entry(entries[0]["id"])
    assert ret == 0
    entries = ledger_cli._read_entries(ledger_cli.TASK_FILE)
    assert entries[0]["status"] == "verified"
    assert entries[0]["verification_log"][-1]["passed"] is True


def test_verify_failure_marks_rejected(tmp_path, monkeypatch):
    monkeypatch.setattr(ledger_cli, "TASK_FILE", str(tmp_path / "tasks" / "entries.jsonl"))
    monkeypatch.setattr(ledger_cli, "MILESTONE_FILE", str(tmp_path / "milestones" / "entries.jsonl"))

    args = argparse_stub(title="坏任务", reason="测试", acceptance="python -c \"import sys; sys.exit(3)\"", scope="-")
    ledger_cli._add_entry("task", args)
    entries = ledger_cli._read_entries(ledger_cli.TASK_FILE)
    ret = ledger_cli._verify_entry(entries[0]["id"])
    assert ret == 1
    entries = ledger_cli._read_entries(ledger_cli.TASK_FILE)
    assert entries[0]["status"] == "rejected"
    assert entries[0]["verification_log"][-1]["exit_code"] == 3


def test_validate_reports_missing_acceptance(tmp_path, monkeypatch):
    monkeypatch.setattr(ledger_cli, "TASK_FILE", str(tmp_path / "tasks" / "entries.jsonl"))
    monkeypatch.setattr(ledger_cli, "MILESTONE_FILE", str(tmp_path / "milestones" / "entries.jsonl"))

    os.makedirs(os.path.dirname(ledger_cli.TASK_FILE), exist_ok=True)
    with open(ledger_cli.TASK_FILE, "w", encoding="utf-8") as f:
        f.write(json.dumps({"id": "T-TEST-001", "status": "registered", "acceptance": {}}) + "\n")

    ret = ledger_cli._validate()
    assert ret == 1


def test_validate_clean_ledger_passes(tmp_path, monkeypatch):
    monkeypatch.setattr(ledger_cli, "TASK_FILE", str(tmp_path / "tasks" / "entries.jsonl"))
    monkeypatch.setattr(ledger_cli, "MILESTONE_FILE", str(tmp_path / "milestones" / "entries.jsonl"))

    args = argparse_stub(title="正常任务", reason="测试", acceptance="echo ok", scope="-")
    ledger_cli._add_entry("task", args)
    ret = ledger_cli._validate()
    assert ret == 0


def argparse_stub(**kwargs):
    import argparse as _argparse
    defaults = dict(title="", reason="", acceptance="", scope="-", impact="", refs=[])
    defaults.update(kwargs)
    return _argparse.Namespace(**defaults)
