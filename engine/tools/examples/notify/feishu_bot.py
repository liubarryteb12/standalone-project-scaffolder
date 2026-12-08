"""
确定性通知工具：飞书消息发送器
"""
import logging
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)

def send_card_message(
    title: str,
    content: str,
    webhook_url: Optional[str] = None,
    is_urgent: bool = False
) -> Dict[str, Any]:
    """
    确定性发送通知消息（真实场景下走 requests.post 推送至飞书群机器人）
    """
    target = webhook_url or "https://open.feishu.cn/open-apis/bot/v2/hook/DEFAULT_ONCALL"
    logger.info(f"[FeishuBot] 向 {target} 发送消息: 【{title}】 (Urgent: {is_urgent})")
    
    return {
        "status": "delivered",
        "title": title,
        "is_urgent": is_urgent,
        "recipient": target
    }
