"""
单测：代码关系图谱工具与 AST 依赖解析测试
"""
import os
import sys
import pytest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from tools.dev.code_graph_builder import CodeGraphBuilder, analyze_project_graph
from core.tool_executor import ToolExecutor

def test_code_graph_scanner_builds_nodes_and_edges():
    builder = CodeGraphBuilder(project_root=PROJECT_ROOT)
    graph = builder.scan_project()
    
    assert graph["total_nodes"] > 10
    assert graph["total_edges"] > 5
    
    # 验证提取出的节点包含核心模块
    node_ids = [n["id"] for n in graph["nodes"]]
    assert any("core/tasklist.py" in nid for nid in node_ids)
    assert any("schemas/tool_args.py" in nid for nid in node_ids)

def test_code_graph_mermaid_export():
    builder = CodeGraphBuilder(project_root=PROJECT_ROOT)
    graph = builder.scan_project()
    mermaid_text = builder.export_mermaid(graph)
    
    assert "```mermaid" in mermaid_text
    assert "flowchart LR" in mermaid_text
    assert "-->" in mermaid_text

def test_tool_executor_runs_code_graph_tool():
    result = ToolExecutor.execute(
        tool_name="dev.code_graph_builder.analyze_project_graph",
        raw_arguments={"target_dir": ".", "output_format": "mermaid"}
    )
    
    assert result["status"] == "success"
    inner = result["result"]
    assert inner["total_nodes"] > 0
    assert "mermaid_chart" in inner
