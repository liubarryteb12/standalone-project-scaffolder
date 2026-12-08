"""
工作人格与认知角色加载引擎 (core/persona_loader.py)
职责：在 Agent 启动或路由分发时，动态注入对应角色的专业认知、心智模型与知识背景。
将 base_persona.md（底座纪律）与专业 persona（领域专家）组合为高凝聚度的系统提示词。
"""
import os
import yaml
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

class PersonaLoader:
    def __init__(self, project_root: Optional[str] = None):
        self.project_root = project_root or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.personas_dir = os.path.join(self.project_root, "personas")
        self.index_path = os.path.join(self.personas_dir, "INDEX.yaml")

    def get_registered_personas(self) -> Dict[str, Any]:
        if not os.path.exists(self.index_path):
            raise FileNotFoundError(f"未找到人格库总索引: {self.index_path}")
        with open(self.index_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
            return {p["id"]: p for p in data.get("personas", [])}

    def assemble_persona_prompt(self, persona_id: str) -> str:
        """
        组合 base_persona 与目标专属 persona 生成完整的注入 Prompt
        """
        personas_map = self.get_registered_personas()
        if persona_id not in personas_map:
            logger.warning(f"[PersonaLoader] 未知人格 ID [{persona_id}]，降级使用基础底座人格。")
            persona_id = "persona-base-engineer"

        # 1. 加载公共工程底座人格
        base_path = os.path.join(self.personas_dir, "base_persona.md")
        base_content = ""
        if os.path.exists(base_path):
            with open(base_path, "r", encoding="utf-8") as f:
                base_content = f.read()

        # 2. 加载目标专属专业人格
        target_meta = personas_map[persona_id]
        target_path = os.path.join(self.project_root, target_meta["path"])
        target_content = ""
        if os.path.exists(target_path) and target_path != base_path:
            with open(target_path, "r", encoding="utf-8") as f:
                target_content = f.read()

        # 3. 结构化拼装
        assembled = (
            f"=== 【当前已被激活的工作人格 Profile: {target_meta.get('title')}】 ===\n\n"
            f"{base_content}\n\n"
            f"---\n\n"
            f"{target_content}\n\n"
            f"================================================================"
        )
        logger.info(f"[PersonaLoader] 成功装载并激活工作人格: [{target_meta.get('name')}] (ID: {persona_id})")
        return assembled

    def resolve_persona_for_skill(self, skill_name: str) -> str:
        """
        根据技能名称自动反向推导最匹配的工作人格
        """
        personas_map = self.get_registered_personas()
        for p_id, p_meta in personas_map.items():
            if skill_name in p_meta.get("bound_skills", []):
                return p_id
        return "persona-base-engineer"
