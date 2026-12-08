"""
外部输入事件定义模型
"""
from typing import Dict, Any, Optional
from pydantic import BaseModel, Field

class IncomingEvent(BaseModel):
    """外部触发进入平台的原始事件模型"""
    event_id: str = Field(..., description="事件唯一 UUID")
    event_type: str = Field(..., description="事件类型枚举，如 alert.service_unhealthy")
    source: str = Field(..., description="事件来源，如 prometheus / feishu / manual")
    timestamp: int = Field(..., description="事件发生毫秒时间戳")
    payload: Dict[str, Any] = Field(default_factory=dict, description="业务负载数据")
