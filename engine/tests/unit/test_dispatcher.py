"""
单测：验证 ROUTER.yaml 路由匹配与参考资产提取
"""
import os
import sys

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from core.dispatcher import Dispatcher

def test_dispatcher_matches_alert_event():
    dispatcher = Dispatcher()
    result = dispatcher.dispatch(
        event_type="alert.service_unhealthy",
        payload={"status_code": 502, "cpu_percent": 95}
    )
    assert result is not None
    assert result["target_skill"] == "skills/stable/ops/service_restart"
    assert result["require_human_approval"] is True
    # 验证提取出的绑定的参考资源
    assert "ref-snippet-feishu-card" in result["required_references"]

def test_dispatcher_unmatched_event():
    dispatcher = Dispatcher()
    result = dispatcher.dispatch(
        event_type="unknown.random_event",
        payload={}
    )
    assert result is None
