"""
单测：工具入参强类型断言防御测试
"""
import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

import pytest
from pydantic import ValidationError
from schemas.tool_args import RestartDeploymentArgs

def test_valid_restart_args():
    """测试合规参数正常通过"""
    args = RestartDeploymentArgs(
        namespace="prod",
        deployment_name="user-service",
        restart_ratio=0.3,
        reason="监控发现内存使用率持续超过90%，进行滚动平滑重启"
    )
    assert args.namespace == "prod"
    assert args.restart_ratio == 0.3

def test_invalid_namespace_rejected():
    """测试非法命名空间被拦截"""
    with pytest.raises(ValidationError):
        RestartDeploymentArgs(
            namespace="hack_env",  # 只允许 prod, staging, dev
            deployment_name="user-service",
            restart_ratio=0.25,
            reason="排查问题重启"
        )

def test_excessive_restart_ratio_rejected():
    """测试重启比例超过 50% 负向红线被直接拦截"""
    with pytest.raises(ValidationError):
        RestartDeploymentArgs(
            namespace="prod",
            deployment_name="user-service",
            restart_ratio=0.8,     # 严禁超过 0.5
            reason="流量过大需要全量重启"
        )

def test_insufficient_reason_rejected():
    """测试理由字数少于10字被拦截"""
    with pytest.raises(ValidationError):
        RestartDeploymentArgs(
            namespace="prod",
            deployment_name="user-service",
            restart_ratio=0.2,
            reason="重启"            # 少于 10 字
        )
