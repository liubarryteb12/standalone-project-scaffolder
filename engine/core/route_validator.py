"""
路由与参考资产物理完整性校验器 (core/route_validator.py)
职责：
1. 校验 ROUTER.yaml 声明式路由字典的必填字段完整性；
2. 校验 target_skill 物理存在且包含合规的 skill.yaml；
3. 校验 required_references 已在 references/INDEX.yaml 登记且指向物理存在的资产；
4. 拦截任何幽灵技能与幽灵引用。
"""
import os
import yaml
import logging
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)


class RouteValidationError(Exception):
    """路由与引用校验失败异常"""
    pass


class RouteValidator:
    def __init__(self, project_root: Optional[str] = None):
        self.project_root = project_root or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.router_file = os.path.join(self.project_root, "ROUTER.yaml")
        self.references_index = os.path.join(self.project_root, "references", "INDEX.yaml")

    def load_references_index(self, index_path: Optional[str] = None) -> Dict[str, Dict[str, Any]]:
        """加载参考资产索引表并返回以 ref_id 为键的映射"""
        file_path = index_path or self.references_index
        if not os.path.exists(file_path):
            raise RouteValidationError(f"未找到参考资产索引文件: {file_path}")

        with open(file_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)

        ref_map = {}
        for item in data.get("references", []):
            ref_id = item.get("id")
            if ref_id:
                ref_map[ref_id] = item
        return ref_map

    def validate_routes_file(
        self,
        router_file_path: Optional[str] = None,
        references_index_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """校验路由配置文件"""
        file_path = router_file_path or self.router_file
        if not os.path.exists(file_path):
            raise RouteValidationError(f"未找到路由配置文件: {file_path}")

        with open(file_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)

        routes = data.get("routes", [])
        if not routes:
            raise RouteValidationError("ROUTER.yaml 中未声明任何有效路由条目")

        ref_map = self.load_references_index(references_index_path)
        errors = []

        required_route_fields = ["id", "name", "trigger", "target_skill"]

        for idx, route in enumerate(routes):
            route_id = route.get("id", f"route-index-{idx}")

            # 1. 必填字段检查
            for field in required_route_fields:
                if field not in route or not route[field]:
                    errors.append(f"路由 [{route_id}] 缺失必填字段: {field}")

            # 2. target_skill 物理存在性检查
            target_skill = route.get("target_skill")
            if target_skill:
                skill_dir = os.path.join(self.project_root, target_skill)
                if not os.path.exists(skill_dir):
                    errors.append(f"路由 [{route_id}] 绑定的目标技能目录不存在: {target_skill}")
                else:
                    skill_meta = os.path.join(skill_dir, "skill.yaml")
                    if not os.path.exists(skill_meta):
                        errors.append(f"路由 [{route_id}] 目标技能缺失元数据文件: {skill_meta}")

            # 3. required_references 存在性与物理可寻址检查
            req_refs = route.get("required_references", [])
            for ref_id in req_refs:
                if ref_id not in ref_map:
                    errors.append(f"路由 [{route_id}] 引用的参考资产未在 references/INDEX.yaml 登记: '{ref_id}'")
                else:
                    ref_info = ref_map[ref_id]
                    rel_path = ref_info.get("path")
                    if not rel_path:
                        errors.append(f"参考资产 [{ref_id}] 未声明物理路径 path")
                    else:
                        full_path = os.path.join(self.project_root, rel_path)
                        if not os.path.exists(full_path):
                            errors.append(f"参考资产 [{ref_id}] 指向的物理文件/目录不存在: {rel_path}")

        if errors:
            raise RouteValidationError(f"路由表校验失败 ({len(errors)} 项错误):\n" + "\n".join(errors))

        return {
            "is_valid": True,
            "routes_checked": len(routes),
            "errors": []
        }

    def validate_all(self) -> Dict[str, Any]:
        """全量路由与参考资产对齐核验"""
        return self.validate_routes_file()
