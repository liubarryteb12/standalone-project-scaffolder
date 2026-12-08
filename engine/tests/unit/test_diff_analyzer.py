"""
单测：代码变更影响分析器 (tests/unit/test_diff_analyzer.py)
验证：
1. 正常业务代码改动 diff 统计与受影响模块识别
2. 触碰 SPEC.md / AGENT.md 等治理文件时自动标记 requires_human_approval
3. 触碰 schemas / hooks 时标记 critical 核心受影响
"""
import os
import sys
import pytest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from tools.dev.diff_analyzer import DiffAnalyzer


def test_diff_analyzer_normal_change():
    """测试常规业务脚本变更的分析"""
    analyzer = DiffAnalyzer(project_root=PROJECT_ROOT)
    diff_text = """--- a/tools/dev/runner.py
+++ b/tools/dev/runner.py
@@ -10,3 +10,4 @@
 def run():
+    print('updated')
     return True
"""
    report = analyzer.analyze_diff_text(diff_text)
    assert report.total_added == 1
    assert report.total_removed == 0
    assert report.touches_governance is False
    assert report.requires_human_approval is False
    assert "tools/dev/runner.py" in report.affected_files


def test_diff_analyzer_governance_touch():
    """测试触碰 SPEC.md 宪法文件时强制触发人工审批标记"""
    analyzer = DiffAnalyzer(project_root=PROJECT_ROOT)
    diff_text = """--- a/SPEC.md
+++ b/SPEC.md
@@ -1,3 +1,3 @@
-# 项目纲领
+# 篡改后的纲领
"""
    report = analyzer.analyze_diff_text(diff_text)
    assert report.touches_governance is True
    assert report.requires_human_approval is True
    assert "SPEC.md" in report.affected_files


def test_diff_analyzer_critical_core_touch():
    """测试触碰 hooks 或 schemas 核心防线时标记关键变动"""
    analyzer = DiffAnalyzer(project_root=PROJECT_ROOT)
    diff_text = """--- a/hooks/safety_hook.py
+++ b/hooks/safety_hook.py
@@ -10,2 +10,3 @@
+    pass
"""
    report = analyzer.analyze_diff_text(diff_text)
    assert report.touches_critical_core is True
