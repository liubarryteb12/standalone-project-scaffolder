"""
项目级技能管理与双层检索引擎 (core/skill_manager.py)

设计哲学：全局精简核心，项目按需适配，技能随项目走。
- 全局技能层 skills/：只保留跨项目通用、少而精的核心技能，随框架升级。
- 项目技能层 project_skills/：每个项目按需安装，随项目仓库走，随项目交付。
- 同名技能项目级覆盖全局级，实现项目定制而不改动框架内核。

职责：
1. 扫描两层技能目录，加载 skill.yaml 元数据并强断言合法性；
2. 统一检索：按任务描述、标签、类别匹配最相关技能；
3. 与 references/INDEX.yaml 对接：技能可声明 required_references，由 RouteValidator 校验物理存在性；
4. 提供 find-for-task 能力，供 AI Agent 最小上下文对齐。
"""
import os
import yaml
import logging
from typing import Dict, Any, List, Optional, Tuple

logger = logging.getLogger(__name__)


class SkillValidationError(Exception):
    """技能元数据非法或物理缺失异常"""
    pass


class SkillManager:
    GLOBAL_SKILLS_DIR = "skills"
    PROJECT_SKILLS_DIR = "project_skills"
    META_FILE = "skill.yaml"
    PROMPT_FILE = "prompt.md"
    INDEX_CARD_FILE = "SKILL_INDEX.md"
    REQUIRED_META_FIELDS = ["name", "description", "status", "invocation_mode", "exit_criteria"]

    def __init__(
        self,
        project_root: Optional[str] = None,
        global_skills_dir: Optional[str] = None,
        project_skills_dir: Optional[str] = None,
    ):
        self.project_root = project_root or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.global_skills_root = os.path.join(
            self.project_root, global_skills_dir or self.GLOBAL_SKILLS_DIR
        )
        self.project_skills_root = os.path.join(
            self.project_root, project_skills_dir or self.PROJECT_SKILLS_DIR
        )
        self.project_index = os.path.join(self.project_skills_root, "INDEX.yaml")
        self.index_card = os.path.join(self.project_skills_root, self.INDEX_CARD_FILE)

    # ---------- 扫描与加载 ----------
    def _scan_dir(self, root: str, layer: str) -> List[Dict[str, Any]]:
        """扫描单层技能目录，返回带 layer 与 path 的技能元数据列表"""
        skills: List[Dict[str, Any]] = []
        if not os.path.isdir(root):
            return skills
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d != "__pycache__"]
            if self.META_FILE not in filenames:
                continue
            meta_path = os.path.join(dirpath, self.META_FILE)
            try:
                with open(meta_path, "r", encoding="utf-8") as f:
                    meta = yaml.safe_load(f) or {}
            except yaml.YAMLError as e:
                raise SkillValidationError(f"技能元数据 YAML 解析失败 [{meta_path}]: {e}")
            if not isinstance(meta, dict):
                raise SkillValidationError(f"技能元数据必须是映射结构: {meta_path}")
            meta["_layer"] = layer
            meta["_path"] = os.path.relpath(dirpath, self.project_root).replace("\\", "/")
            meta["_prompt_exists"] = os.path.exists(os.path.join(dirpath, self.PROMPT_FILE))
            skills.append(meta)
        return skills

    def list_skills(self, include_global: bool = True) -> List[Dict[str, Any]]:
        """
        列出全部技能，项目级优先去重（同名 name 项目级覆盖全局级）。
        返回顺序：项目级在前，全局级在后。
        """
        project_skills = self._scan_dir(self.project_skills_root, "project")
        seen = {s.get("name") for s in project_skills}
        merged = list(project_skills)
        if include_global:
            for s in self._scan_dir(self.global_skills_root, "global"):
                if s.get("name") in seen:
                    logger.info(
                        f"[SkillManager] 项目级技能 [{s.get('name')}] 覆盖全局同名技能 [{s.get('_path')}]"
                    )
                    continue
                merged.append(s)
                seen.add(s.get("name"))
        return merged

    def get_skill(self, name: str) -> Optional[Dict[str, Any]]:
        """按 name 精确取技能，项目级优先"""
        for s in self.list_skills(include_global=True):
            if s.get("name") == name:
                return s
        return None

    # ---------- 校验 ----------
    def validate_skill_meta(self, meta: Dict[str, Any]) -> List[str]:
        """校验单个技能元数据，返回问题列表"""
        issues: List[str] = []
        for field in self.REQUIRED_META_FIELDS:
            if not meta.get(field):
                issues.append(f"缺失必填字段: {field}")
        inv = meta.get("invocation_mode")
        if inv is not None and not isinstance(inv, list):
            issues.append("invocation_mode 必须是列表")
        exit_c = meta.get("exit_criteria")
        if exit_c is not None and not isinstance(exit_c, list):
            issues.append("exit_criteria 必须是列表")
        return issues

    def validate_all(self) -> Dict[str, Any]:
        """全量校验两层技能元数据合法性"""
        issues: List[str] = []
        skills = self.list_skills(include_global=True)
        for s in skills:
            label = f"[{s.get('_layer')}] {s.get('name')} ({s.get('_path')})"
            for problem in self.validate_skill_meta(s):
                issues.append(f"{label}: {problem}")
            if not s.get("_prompt_exists"):
                issues.append(f"{label}: 缺失 prompt.md")
        return {
            "is_valid": len(issues) == 0,
            "total_skills": len(skills),
            "project_skills": sum(1 for s in skills if s.get("_layer") == "project"),
            "global_skills": sum(1 for s in skills if s.get("_layer") == "global"),
            "issues": issues,
        }

    # ---------- 检索 ----------
    def _score(self, meta: Dict[str, Any], task: str) -> int:
        """基于任务描述计算技能相关度（中文按 2-gram 分词）"""
        from core.reference_manager import tokenize_for_search

        task_clean = task.lower()
        score = 0
        name = str(meta.get("name", "")).lower()
        title = str(meta.get("title", "")).lower()
        desc = str(meta.get("description", "")).lower()

        for token in {t for t in tokenize_for_search(task_clean) if len(t) >= 2}:
            if token in name:
                score += 3
            if token in title:
                score += 2
            if token in desc:
                score += 1
        for kw in meta.get("keywords", []) or []:
            if str(kw).lower() in task_clean:
                score += 2
        for tag in meta.get("applicable_tags", []) or []:
            if str(tag).lower() in task_clean:
                score += 2
        # 项目级技能轻微加权，体现"项目按需适配优先"；仅在有真实命中时生效，
        # 避免相关度为零的项目技能靠加权挤进推荐结果。
        if score > 0 and meta.get("_layer") == "project":
            score += 1
        return score

    def find_for_task(self, task: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """按任务描述推荐最相关技能"""
        scored = [(self._score(s, task), s) for s in self.list_skills(include_global=True)]
        scored = [(score, s) for score, s in scored if score > 0]
        scored.sort(key=lambda x: x[0], reverse=True)
        return [s for _, s in scored[:top_k]]

    def load_prompt(self, skill_name: str) -> str:
        """读取指定技能的 prompt.md 全文"""
        skill = self.get_skill(skill_name)
        if not skill:
            raise SkillValidationError(f"技能不存在: {skill_name}")
        prompt_path = os.path.join(self.project_root, skill["_path"], self.PROMPT_FILE)
        if not os.path.exists(prompt_path):
            raise SkillValidationError(f"技能缺失 prompt.md: {prompt_path}")
        with open(prompt_path, "r", encoding="utf-8") as f:
            return f.read()

    # ---------- 轻量索引层（省 token） ----------
    def _index_tags(self, meta: Dict[str, Any]) -> str:
        """取 applicable_tags 与 keywords 的前若干项，拼成紧凑标签串"""
        tags = list(meta.get("applicable_tags") or []) + list(meta.get("keywords") or [])
        seen = set()
        picked: List[str] = []
        for tag in tags:
            text = str(tag)
            if text in seen:
                continue
            seen.add(text)
            picked.append(text)
            if len(picked) >= 3:
                break
        return ",".join(picked) if picked else "-"

    def build_index_card(self) -> str:
        """
        生成 compact markdown 速览卡：agent 会话开始读这一张卡即可掌握全部技能。
        分项目级（随项目走）与全局核心（随框架走）两块，每技能一行，不展开 prompt 全文。
        """
        skills = self.list_skills(include_global=True)

        def render_table(layer: str) -> List[str]:
            rows = [s for s in skills if s.get("_layer") == layer]
            lines = [
                "| name | 一句话说明 | tags |",
                "| --- | --- | --- |",
            ]
            for s in rows:
                desc = str(s.get("description", "") or "").replace("|", "/").replace("\n", " ")
                if len(desc) > 40:
                    desc = desc[:40] + "..."
                name = str(s.get("name", "")).replace("|", "/")
                tags = self._index_tags(s).replace("|", "/")
                lines.append(f"| {name} | {desc} | {tags} |")
            return lines

        lines = [
            "# 技能速览卡",
            "用法提示：先用 find-for-task 命中，再用 show 取全文，勿逐个打开文件。",
            "",
            "## 项目级技能（project，随项目走）",
        ]
        lines.extend(render_table("project"))
        lines.append("")
        lines.append("## 全局核心技能（global，随框架走）")
        lines.extend(render_table("global"))
        lines.append("")
        return "\n".join(lines)

    def build_index_json(self) -> Dict[str, Any]:
        """返回机器可读的精简索引 dict，不含 prompt 全文，供 CLI --json 使用"""
        skills = self.list_skills(include_global=True)
        entries: List[Dict[str, Any]] = []
        for s in skills:
            desc = str(s.get("description", "") or "")
            entries.append(
                {
                    "name": s.get("name"),
                    "layer": s.get("_layer"),
                    "path": s.get("_path"),
                    "title": s.get("title", s.get("name")),
                    "description": desc[:40] + ("..." if len(desc) > 40 else ""),
                    "tags": list(s.get("applicable_tags") or []),
                    "invocation_mode": list(s.get("invocation_mode") or []),
                }
            )
        return {
            "version": "1.0.0",
            "total": len(entries),
            "project": sum(1 for e in entries if e["layer"] == "project"),
            "global": sum(1 for e in entries if e["layer"] == "global"),
            "skills": entries,
        }

    def refresh_index_card(self) -> str:
        """生成并落盘 project_skills/SKILL_INDEX.md 技能地图快照，返回相对路径"""
        content = self.build_index_card()
        os.makedirs(os.path.dirname(self.index_card), exist_ok=True)
        with open(self.index_card, "w", encoding="utf-8") as f:
            f.write(content)
        return os.path.relpath(self.index_card, self.project_root).replace("\\", "/")

    # ---------- 索引对接 ----------
    def project_index_entries(self) -> List[Dict[str, Any]]:
        """读取 project_skills/INDEX.yaml 已登记条目"""
        if not os.path.exists(self.project_index):
            return []
        with open(self.project_index, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f) or {}
        return data.get("skills", [])

    def sync_project_index(self) -> Dict[str, Any]:
        """
        把 project_skills/ 下扫描到的项目级技能同步登记进 INDEX.yaml。
        物理存在性强断言：只登记确有 skill.yaml 的技能。
        """
        scanned = self._scan_dir(self.project_skills_root, "project")
        entries = [
            {
                "id": f"skill-project-{s['name']}",
                "name": s["name"],
                "path": s["_path"],
                "title": s.get("title", s["name"]),
                "description": s.get("description", ""),
                "status": s.get("status", "in-progress"),
                "invocation_mode": s.get("invocation_mode", []),
                "required_references": s.get("required_references", []),
            }
            for s in scanned
        ]
        os.makedirs(os.path.dirname(self.project_index), exist_ok=True)
        with open(self.project_index, "w", encoding="utf-8") as f:
            yaml.dump(
                {"version": "1.0.0", "skills": entries},
                f,
                allow_unicode=True,
                sort_keys=False,
            )
        card_path = self.refresh_index_card()
        return {
            "registered": len(entries),
            "index_path": os.path.relpath(self.project_index, self.project_root),
            "card_path": card_path,
        }
