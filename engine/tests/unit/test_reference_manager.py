"""
单测：参考资产与项目规范索引管理器 (tests/unit/test_reference_manager.py)
验证：
1. references/INDEX.yaml 列表加载与分类过滤
2. 关键词与标签智能检索 (search)
3. 动态注册新项目规范 (register) 并验证物理文件存在性
4. 任务驱动规范推荐 (find_specs_for_task)
5. 变异反证：注册幽灵文件或缺失必填字段必须抛出异常
"""
import os
import sys
import subprocess
import pytest
import yaml

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from core.reference_manager import ReferenceManager, ReferenceRegistrationError


def test_reference_manager_list():
    """测试读取现有参考资产索引列表"""
    manager = ReferenceManager(project_root=PROJECT_ROOT)
    refs = manager.list_references()
    assert len(refs) >= 4
    
    docs = manager.list_references(category="doc")
    assert any(d["id"] == "ref-doc-internal-api-std" for d in docs)


def test_reference_manager_search():
    """测试根据关键词或标签检索规范"""
    manager = ReferenceManager(project_root=PROJECT_ROOT)
    
    # 按标签检索
    results = manager.search(tag="retry")
    assert len(results) > 0
    assert any("retry" in r["id"] for r in results)
    
    # 按关键词检索
    api_results = manager.search(keyword="RESTful")
    assert len(api_results) > 0
    assert "internal_api_standard" in api_results[0]["path"]


def test_reference_manager_find_specs_for_task():
    """测试根据任务描述智能推荐应阅读的规范清单"""
    manager = ReferenceManager(project_root=PROJECT_ROOT)
    
    # 模拟一个涉及接口脚手架的任务
    task_desc = "编写一个新功能的 HTTP 业务接口脚手架并添加重试机制"
    matched_refs = manager.find_specs_for_task(task_desc)
    
    assert len(matched_refs) >= 1
    ref_ids = [r["id"] for r in matched_refs]
    assert "ref-doc-internal-api-std" in ref_ids or "ref-snippet-retry-decorator" in ref_ids


def test_tokenize_for_search_handles_cjk_2gram():
    """中文感知分词：ASCII 词整体保留，连续 CJK 段切 2-gram"""
    from core.reference_manager import tokenize_for_search

    tokens = tokenize_for_search("重试机制 retry_3")
    assert "重试" in tokens
    assert "机制" in tokens
    assert "retry_3" in tokens

    # 单字 CJK 段保留单字
    assert "重" in tokenize_for_search("重")


def test_find_specs_for_task_chinese_tokenization():
    """纯中文任务描述必须能命中预置规范（2-gram 分词）"""
    manager = ReferenceManager(project_root=PROJECT_ROOT)
    matched = manager.find_specs_for_task("编写接口脚手架并添加重试")
    ids = [r["id"] for r in matched]
    assert "ref-doc-internal-api-std" in ids or "ref-snippet-retry-decorator" in ids


def test_reference_manager_register_and_validate(tmp_path):
    """测试动态注册一份新项目的专有工作规范"""
    # 构造临时工作区与索引
    index_file = tmp_path / "INDEX.yaml"
    index_file.write_text("version: '1.0.0'\nreferences: []\n", encoding="utf-8")
    
    # 创建真实存在的规范文件
    docs_dir = tmp_path / "references" / "docs"
    docs_dir.mkdir(parents=True)
    rule_file = docs_dir / "custom_finance_rules.md"
    rule_file.write_text("# 专有财务计算红线\n- 必须保留两位小数", encoding="utf-8")
    
    manager = ReferenceManager(project_root=str(tmp_path), index_file=str(index_file))
    
    # 正常注册
    manager.register(
        ref_id="ref-doc-finance-custom",
        category="doc",
        path="references/docs/custom_finance_rules.md",
        title="XX项目专有财务计算红线",
        description="规定财务计算精度与舍入规则",
        applicable_tags=["finance", "audit"]
    )
    
    # 验证已持久化
    refs = manager.list_references()
    assert len(refs) == 1
    assert refs[0]["id"] == "ref-doc-finance-custom"
    
    # 验证索引文件合法
    with open(index_file, "r", encoding="utf-8") as f:
        data = yaml.safe_load(f)
    assert len(data["references"]) == 1


def test_reference_manager_mutation_counter_evidence(tmp_path):
    """
    变异反证：试图注册一个不存在的幽灵规范文件，
    必须触发 ReferenceRegistrationError，杜绝虚假挂载。
    """
    index_file = tmp_path / "INDEX.yaml"
    index_file.write_text("version: '1.0.0'\nreferences: []\n", encoding="utf-8")
    
    manager = ReferenceManager(project_root=str(tmp_path), index_file=str(index_file))
    
    with pytest.raises(ReferenceRegistrationError) as exc_info:
        manager.register(
            ref_id="ref-ghost",
            category="doc",
            path="references/docs/nonexistent_ghost_spec.md",
            title="幽灵规范",
            description="不存在的文件"
        )
    assert "不存在" in str(exc_info.value)


def test_reference_cli_validate_exits_zero_on_windows_console():
    """
    Windows 控制台默认为 GBK，CLI 直接输出 ✅ 会抛 UnicodeEncodeError 导致
    验收命令非零退出。子进程必须以真实控制台编码复现，断言 Exit code 0。
    """
    env = {k: v for k, v in os.environ.items() if k != "PYTHONIOENCODING"}
    proc = subprocess.run(
        [sys.executable, "tools/dev/reference_cli.py", "validate"],
        cwd=PROJECT_ROOT,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
    )
    assert proc.returncode == 0, proc.stderr
