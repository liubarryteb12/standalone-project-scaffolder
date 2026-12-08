"""
单测：路由与参考资产物理完整性校验器 (tests/unit/test_route_validator.py)
验证：
1. ROUTER.yaml 路由完整性
2. target_skill 物理存在且包含 skill.yaml
3. required_references 存在于 references/INDEX.yaml 且物理文件存在
4. 变异反证：幽灵技能与幽灵引用必须被拦截
"""
import os
import sys
import pytest
import yaml

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from core.route_validator import RouteValidator, RouteValidationError


def test_route_validator_production_routes():
    """测试当前平台所有生产/示例路由全部合法且物理引用真实存在"""
    validator = RouteValidator(project_root=PROJECT_ROOT)
    report = validator.validate_all()
    
    assert report["is_valid"] is True, f"路由校验失败: {report.get('errors')}"
    assert report["routes_checked"] >= 3


def test_route_validator_ghost_skill_mutation(tmp_path):
    """变异反证：若路由指向不存在的技能目录，必须拦截"""
    router_data = {
        "version": "1.0.0",
        "routes": [
            {
                "id": "route-ghost-test",
                "name": "幽灵路由测试",
                "trigger": {"event_type": "test"},
                "target_skill": "skills/stable/dev/nonexistent_skill_xyz",
                "required_references": []
            }
        ]
    }
    router_file = tmp_path / "ROUTER.yaml"
    router_file.write_text(yaml.dump(router_data), encoding="utf-8")
    
    validator = RouteValidator(project_root=PROJECT_ROOT)
    with pytest.raises(RouteValidationError) as exc_info:
        validator.validate_routes_file(str(router_file))
    
    assert "nonexistent_skill_xyz" in str(exc_info.value)


def test_route_validator_ghost_reference_mutation(tmp_path):
    """变异反证：若路由引用了未在 references/INDEX.yaml 登记或物理不存在的参考文件，必须拦截"""
    router_data = {
        "version": "1.0.0",
        "routes": [
            {
                "id": "route-ghost-ref-test",
                "name": "幽灵参考测试",
                "trigger": {"event_type": "test"},
                "target_skill": "skills/stable/dev/api_scaffold",
                "required_references": ["ref-ghost-unregistered-item"]
            }
        ]
    }
    router_file = tmp_path / "ROUTER.yaml"
    router_file.write_text(yaml.dump(router_data), encoding="utf-8")
    
    validator = RouteValidator(project_root=PROJECT_ROOT)
    with pytest.raises(RouteValidationError) as exc_info:
        validator.validate_routes_file(str(router_file))
    
    assert "ref-ghost-unregistered-item" in str(exc_info.value)
