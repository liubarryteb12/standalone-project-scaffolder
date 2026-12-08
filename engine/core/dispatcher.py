"""
事件分发器 (Dispatcher)
职责：加载 ROUTER.yaml，基于事件特征匹配对应的 Skill，并检索其绑定的 References。
"""
import os
import yaml
from typing import Dict, Any, Optional, List

class Dispatcher:
    def __init__(self, router_path: Optional[str] = None):
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.router_path = router_path or os.path.join(base_dir, "ROUTER.yaml")
        self.routes = self._load_routes()

    def _load_routes(self) -> List[Dict[str, Any]]:
        if not os.path.exists(self.router_path):
            raise FileNotFoundError(f"未找到路由配置文件: {self.router_path}")
        with open(self.router_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
            return data.get("routes", [])

    def dispatch(self, event_type: str, payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        根据事件类型与 payload 判定命中的路由规约
        """
        for route in self.routes:
            trigger = route.get("trigger", {})
            if trigger.get("event_type") == event_type:
                # 真实生产环境可使用 simpleeval 做安全表达式判定
                return {
                    "route_id": route.get("id"),
                    "name": route.get("name"),
                    "assigned_persona": route.get("assigned_persona", "persona-base-engineer"),
                    "target_skill": route.get("target_skill"),
                    "required_references": route.get("required_references", []),
                    "require_human_approval": route.get("require_human_approval", False),
                    "fallback_action": route.get("fallback_action")
                }
        return None
