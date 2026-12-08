"""
确定性代码关系图谱生成器 (AST-based Code Graph Builder)
使用 Python 原生 ast 模块静态扫描工程代码，提取模块、导入依赖与调用拓扑，
支持导出 Mermaid 依赖图、结构化 JSON 及循环引用检测。
"""
import os
import ast
from typing import Dict, Any, List, Set, Tuple

class CodeGraphBuilder:
    def __init__(self, project_root: str, exclude_dirs: Tuple[str, ...] = None):
        self.project_root = os.path.abspath(project_root)
        self.exclude_dirs = exclude_dirs or (
            ".git", "__pycache__", ".pytest_cache", "storage", "venv", ".idea"
        )

    def scan_project(self) -> Dict[str, Any]:
        """扫描工程目录并构建节点与边"""
        nodes: List[Dict[str, Any]] = []
        edges: List[Dict[str, str]] = []
        modules_map: Dict[str, str] = {}  # 模块名 -> 相对文件路径

        # 1. 搜集所有 py 文件
        py_files: List[str] = []
        for root, dirs, files in os.walk(self.project_root):
            dirs[:] = [d for d in dirs if d not in self.exclude_dirs]
            for file in files:
                if file.endswith(".py"):
                    full_path = os.path.join(root, file)
                    rel_path = os.path.relpath(full_path, self.project_root).replace("\\", "/")
                    py_files.append(rel_path)
                    
                    # 推导模块名，如 core/dispatcher.py -> core.dispatcher
                    mod_name = rel_path.replace(".py", "").replace("/", ".")
                    if mod_name.endswith(".__init__"):
                        mod_name = mod_name[:-9]
                    modules_map[mod_name] = rel_path
                    nodes.append({
                        "id": rel_path,
                        "module_name": mod_name,
                        "type": self._classify_module_type(rel_path)
                    })

        # 2. 解析 AST 提取导入依赖 (Edges)
        circular_warnings: List[str] = []
        direct_deps: Dict[str, Set[str]] = {f: set() for f in py_files}

        for rel_path in py_files:
            abs_path = os.path.join(self.project_root, rel_path)
            try:
                with open(abs_path, "r", encoding="utf-8") as f:
                    tree = ast.parse(f.read(), filename=rel_path)
            except Exception:
                continue

            for node in ast.walk(tree):
                imported_mods = []
                if isinstance(node, ast.Import):
                    for alias in node.names:
                        imported_mods.append(alias.name)
                elif isinstance(node, ast.ImportFrom):
                    if node.module:
                        imported_mods.append(node.module)

                for mod in imported_mods:
                    # 匹配是否属于工程内部模块
                    matched_file = self._match_internal_module(mod, modules_map)
                    if matched_file and matched_file != rel_path:
                        edges.append({
                            "source": rel_path,
                            "target": matched_file,
                            "relation": "imports"
                        })
                        direct_deps[rel_path].add(matched_file)

        # 3. 简单双向循环依赖检测
        seen_pairs = set()
        for src, targets in direct_deps.items():
            for tgt in targets:
                if src in direct_deps.get(tgt, set()):
                    pair_key = tuple(sorted([src, tgt]))
                    if pair_key not in seen_pairs:
                        seen_pairs.add(pair_key)
                        circular_warnings.append(f"发现双向循环引用: {src} <--> {tgt}")

        # 去重 edges
        unique_edges = []
        seen_edges = set()
        for e in edges:
            key = (e["source"], e["target"])
            if key not in seen_edges:
                seen_edges.add(key)
                unique_edges.append(e)

        return {
            "total_nodes": len(nodes),
            "total_edges": len(unique_edges),
            "nodes": nodes,
            "edges": unique_edges,
            "circular_warnings": circular_warnings
        }

    def export_mermaid(self, graph_data: Dict[str, Any]) -> str:
        """导出 Markdown Mermaid 关系图"""
        lines = ["```mermaid", "flowchart LR"]
        
        # 节点定义
        for node in graph_data["nodes"]:
            nid = self._sanitize_id(node["id"])
            label = f"{node['id']}\\n[{node['type']}]"
            lines.append(f'    {nid}["{label}"]')

        # 边定义
        for edge in graph_data["edges"]:
            sid = self._sanitize_id(edge["source"])
            tid = self._sanitize_id(edge["target"])
            lines.append(f"    {sid} --> {tid}")

        lines.append("```")
        return "\n".join(lines)

    def _sanitize_id(self, path: str) -> str:
        return path.replace("/", "_").replace(".", "_").replace("-", "_")

    def _classify_module_type(self, path: str) -> str:
        if path.startswith("core/"):
            return "RuntimeCore"
        elif path.startswith("tools/"):
            return "DeterministicTool"
        elif path.startswith("schemas/"):
            return "SchemaDefense"
        elif path.startswith("hooks/"):
            return "LifecycleHook"
        elif path.startswith("storage/"):
            return "StorageAudit"
        elif path.startswith("tests/"):
            return "Test"
        return "Application"

    def _match_internal_module(self, imported_mod: str, modules_map: Dict[str, str]) -> str:
        if imported_mod in modules_map:
            return modules_map[imported_mod]
        # 针对 from core.dispatcher import Dispatcher 等子包前缀匹配
        parts = imported_mod.split(".")
        while parts:
            prefix = ".".join(parts)
            if prefix in modules_map:
                return modules_map[prefix]
            parts.pop()
        return None

def analyze_project_graph(target_dir: str = ".", output_format: str = "mermaid") -> Dict[str, Any]:
    """供 ToolExecutor 调用的受控入口函数"""
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    scan_path = os.path.join(base_dir, target_dir) if target_dir != "." else base_dir
    builder = CodeGraphBuilder(project_root=scan_path)
    data = builder.scan_project()
    
    result = {
        "status": "success",
        "total_nodes": data["total_nodes"],
        "total_edges": data["total_edges"],
        "circular_warnings": data["circular_warnings"]
    }
    if output_format == "mermaid":
        result["mermaid_chart"] = builder.export_mermaid(data)
    elif output_format == "json":
        result["graph_data"] = data
    else:
        result["summary"] = f"分析完成: 共 {data['total_nodes']} 个模块节点，{data['total_edges']} 条导入关系。"

    return result
