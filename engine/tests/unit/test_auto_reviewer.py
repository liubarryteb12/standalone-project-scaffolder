"""
单测：自动化六维代码审查器 (tests/unit/test_auto_reviewer.py)
基于 stop_wishing_review 规约验证：
1. 正确性检查 (语法校验)
2. 安全红线 (调用 HardcodeScanner)
3. 最小差异行数合规
4. 单测覆盖率对齐 (代码文件有对应 test_*.py)
5. 综合审查结论评定 (PASS / BLOCKED)
"""
import os
import sys
import pytest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from tools.dev.auto_reviewer import AutoReviewer, ReviewVerdict


def test_auto_reviewer_clean_code(tmp_path):
    """测试合规干净代码审查结果为 PASS"""
    reviewer = AutoReviewer(project_root=PROJECT_ROOT)
    
    clean_code = "def add(a: int, b: int) -> int:\n    return a + b\n"
    test_file = tmp_path / "sample_service.py"
    test_file.write_text(clean_code, encoding="utf-8")
    
    report = reviewer.review_file(str(test_file), diff_lines=15)
    assert report.verdict == ReviewVerdict.PASS
    assert report.syntax_valid is True
    assert report.hardcode_violations == 0


def test_auto_reviewer_syntax_error(tmp_path):
    """测试存在语法错误的代码审查结果为 BLOCKED"""
    reviewer = AutoReviewer(project_root=PROJECT_ROOT)
    
    bad_syntax = "def broken(\n    return"
    test_file = tmp_path / "broken.py"
    test_file.write_text(bad_syntax, encoding="utf-8")
    
    report = reviewer.review_file(str(test_file), diff_lines=10)
    assert report.verdict == ReviewVerdict.BLOCKED
    assert report.syntax_valid is False
    assert "SyntaxError" in report.issues[0]


def test_auto_reviewer_hardcode_violation(tmp_path):
    """测试代码包含硬编码本地绝对路径时触发安全违例与阻断"""
    reviewer = AutoReviewer(project_root=PROJECT_ROOT)
    
    hardcode_code = 'ROOT_PATH = "C:\\\\Users\\\\Administrator\\\\secret\\\\data"\n'
    test_file = tmp_path / "leak_path.py"
    test_file.write_text(hardcode_code, encoding="utf-8")
    
    report = reviewer.review_file(str(test_file), diff_lines=5)
    assert report.verdict == ReviewVerdict.BLOCKED
    assert report.hardcode_violations > 0
    assert any("绝对路径" in issue or "硬编码" in issue for issue in report.issues)
