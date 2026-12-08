"""
参考资产与项目规范索引管理器 (core/reference_manager.py)
职责：
1. 管理与维护 references/INDEX.yaml 权威索引；
2. 为 AI Agent 提供按标签、关键词、任务描述精准检索规范的寻路接口；
3. 支持动态注册新项目专属规范，并实施“物理文件非空存在”的强断言；
4. 杜绝幽灵引用与标准漂移。
"""
import os
import re
import yaml
import logging
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)

_TOKEN_RE = re.compile(r"[a-z0-9_]+|[一-鿿]+")


def tokenize_for_search(text: str) -> List[str]:
    """
    中文感知分词：ASCII 词整体保留并小写化，连续 CJK 段按 2-gram 切分。

    "重试机制 retry_3" -> ["重试", "试机", "机制", "retry_3"]
    单字 CJK 段保留单字。2-gram 让纯中文任务描述也能与规约正文产生交集，
    避免整段中文作为一个 token 而永远匹配不上。
    """
    tokens: List[str] = []
    for run in _TOKEN_RE.findall(str(text).lower()):
        if run[0].isascii():
            tokens.append(run)
        elif len(run) == 1:
            tokens.append(run)
        else:
            tokens.extend(run[i:i + 2] for i in range(len(run) - 1))
    return tokens


class ReferenceRegistrationError(Exception):
    """参考规范注册异常"""
    pass


class ReferenceManager:
    VALID_CATEGORIES = {"doc", "snippet", "project"}

    def __init__(self, project_root: Optional[str] = None, index_file: Optional[str] = None):
        self.project_root = project_root or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.index_file = index_file or os.path.join(self.project_root, "references", "INDEX.yaml")

    def load_index(self) -> Dict[str, Any]:
        """安全读取索引文件"""
        if not os.path.exists(self.index_file):
            return {"version": "1.0.0", "references": []}
        with open(self.index_file, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        if "references" not in data or not isinstance(data["references"], list):
            data["references"] = []
        return data

    def save_index(self, data: Dict[str, Any]) -> None:
        """保存索引文件"""
        os.makedirs(os.path.dirname(os.path.abspath(self.index_file)), exist_ok=True)
        with open(self.index_file, "w", encoding="utf-8") as f:
            yaml.dump(data, f, allow_unicode=True, sort_keys=False)
        logger.info(f"[ReferenceManager] 索引文件已更新: {self.index_file}")

    def list_references(self, category: Optional[str] = None) -> List[Dict[str, Any]]:
        """按分类列出所有参考资产"""
        data = self.load_index()
        refs = data.get("references", [])
        if category:
            return [r for r in refs if r.get("category") == category]
        return refs

    def search(self, keyword: Optional[str] = None, tag: Optional[str] = None) -> List[Dict[str, Any]]:
        """按关键词或标签检索规范"""
        refs = self.list_references()
        matched = []

        kw_clean = keyword.strip().lower() if keyword else None
        tag_clean = tag.strip().lower() if tag else None

        for r in refs:
            # 标签匹配
            if tag_clean:
                tags = [t.lower() for t in r.get("applicable_tags", [])]
                if tag_clean in tags:
                    matched.append(r)
                    continue

            # 关键词匹配 (搜索 id, title, description, path)
            if kw_clean:
                search_corpus = f"{r.get('id', '')} {r.get('title', '')} {r.get('description', '')} {r.get('path', '')}".lower()
                if kw_clean in search_corpus:
                    matched.append(r)
                    continue

        return matched

    def find_specs_for_task(self, task_description: str) -> List[Dict[str, Any]]:
        """
        基于任务描述智能推荐应阅读的只读规范与代码范例
        供 AI Agent 在任务开始前调用，实现“按需精准装载最小上下文”。
        使用 2-gram 分词，纯中文任务同样可命中。
        """
        tokens = {t for t in tokenize_for_search(task_description) if len(t) >= 2}
        if not tokens:
            return []
        refs = self.list_references()
        candidates = []

        for r in refs:
            score = 0
            tags = [str(t).lower() for t in r.get("applicable_tags", [])]
            corpus = " ".join([
                str(r.get("id", "")),
                str(r.get("title", "")),
                str(r.get("description", "")),
                str(r.get("path", "")),
            ] + tags).lower()

            # 任务词与规范语料求交，标签命中额外加权
            for token in tokens:
                if token in corpus:
                    score += 1
            for tag in tags:
                if tag and tag in tokens:
                    score += 2

            if score > 0:
                candidates.append((score, r))

        # 按关联度降序排序
        candidates.sort(key=lambda x: x[0], reverse=True)
        return [c[1] for c in candidates]

    def register(
        self,
        ref_id: str,
        category: str,
        path: str,
        title: str,
        description: str,
        bound_skills: Optional[List[str]] = None,
        applicable_tags: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        向索引登记一份新的参考资产或项目专有规范
        强制要求：指向的物理文件必须真实存在！
        """
        if not ref_id or not ref_id.strip():
            raise ReferenceRegistrationError("ref_id 不可为空")

        if category not in self.VALID_CATEGORIES:
            raise ReferenceRegistrationError(f"category 非法: '{category}', 必须在 {self.VALID_CATEGORIES} 内")

        if not path or not path.strip():
            raise ReferenceRegistrationError("path 不可为空")

        # 物理存在性强断言
        full_path = os.path.join(self.project_root, path)
        if not os.path.exists(full_path):
            raise ReferenceRegistrationError(f"注册失败：指定的文件物理不存在: '{path}' (完整路径: {full_path})")

        if not os.path.isfile(full_path) and not os.path.isdir(full_path):
            raise ReferenceRegistrationError(f"注册失败：指定路径不是合法文件或目录: '{path}'")

        if not title or not title.strip():
            raise ReferenceRegistrationError("title 规范标题不可为空")

        data = self.load_index()
        refs = data.get("references", [])

        # 检查是否重复注册，若已存在则更新，否则追加
        existing_idx = None
        for i, r in enumerate(refs):
            if r.get("id") == ref_id:
                existing_idx = i
                break

        new_entry = {
            "id": ref_id,
            "category": category,
            "path": path.replace("\\", "/"),
            "title": title.strip(),
            "description": description.strip(),
            "applicable_tags": applicable_tags or [],
            "bound_skills": bound_skills or []
        }

        if existing_idx is not None:
            refs[existing_idx] = new_entry
            logger.info(f"[ReferenceManager] 已更新现有规范索引: {ref_id}")
        else:
            refs.append(new_entry)
            logger.info(f"[ReferenceManager] 已登记全新规范索引: {ref_id} ({path})")

        data["references"] = refs
        self.save_index(data)
        return new_entry

    def validate_all(self) -> Dict[str, Any]:
        """全量自检索引中所有登记条目的物理可寻址性"""
        refs = self.list_references()
        errors = []
        for r in refs:
            ref_id = r.get("id", "unknown")
            path = r.get("path")
            if not path:
                errors.append(f"条目 [{ref_id}] 缺失 path 字段")
                continue
            full_path = os.path.join(self.project_root, path)
            if not os.path.exists(full_path):
                errors.append(f"条目 [{ref_id}] 指向的文件物理不存在: {path}")

        return {
            "is_valid": len(errors) == 0,
            "total_references": len(refs),
            "errors": errors
        }
