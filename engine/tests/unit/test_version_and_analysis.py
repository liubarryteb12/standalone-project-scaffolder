"""
单测：版本控制器全量加载核验与回滚、统一知识台账校验测试
"""
import os
import sys
import json
from datetime import datetime, timezone
import pytest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from core.version_controller import VersionController

def test_full_load_verification():
    """测试全量加载核验：精简后的 7 大核心板块必须 100% 存在且通过"""
    vc = VersionController(project_root=PROJECT_ROOT)
    report = vc.full_load_verification()
    
    assert report["total_blocks"] == 7
    assert report["failed_blocks"] == 0
    assert report["passed_blocks"] == 7
    assert report["details"]["governance"]["status"] == "PASS"
    assert report["details"]["runtime_controls"]["status"] == "PASS"
    assert report["details"]["ledgers"]["status"] == "PASS"

def test_create_baseline_and_rollback(tmp_path):
    """测试创建 MVP 黄金快照及原子回滚"""
    vc = VersionController(project_root=PROJECT_ROOT)
    vc.baseline_storage = str(tmp_path)
    
    # 创建快照
    snap_dir = vc.create_baseline("test-v1-snap")
    assert os.path.exists(snap_dir)
    assert os.path.exists(os.path.join(snap_dir, "SPEC.md"))
    
    # 模拟回滚单个板块
    success = vc.rollback(tag="test-v1-snap", block_name="governance")
    assert success is True

def test_knowledge_ledger_integrity_and_expiry():
    """测试统一知识台账 (knowledge_ledger.jsonl) 的完整性与 180 天有效期约束"""
    ledger_file = os.path.join(PROJECT_ROOT, "ledger", "knowledge_ledger.jsonl")
    assert os.path.exists(ledger_file)
    
    today = datetime.now(timezone.utc).date()
    entries = []
    with open(ledger_file, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            entries.append(json.loads(line))
            
    assert len(entries) >= 3
    valid_types = {"pitfall", "pattern", "reuse"}
    for item in entries:
        assert item["type"] in valid_types
        assert "title" in item and len(item["title"]) > 0
        assert "enforced_by" in item
        enforced_path = os.path.join(PROJECT_ROOT, item["enforced_by"])
        assert os.path.exists(enforced_path), f"台账条目 {item['id']} 的 enforced_by 文件不存在: {enforced_path}"
        assert "expires_at" in item
        exp_date = datetime.strptime(item["expires_at"], "%Y-%m-%d").date()
        diff_days = (exp_date - today).days
        assert 0 <= diff_days <= 180, f"台账条目 {item['id']} 的有效期非法: {item['expires_at']} (距今 {diff_days} 天)"
