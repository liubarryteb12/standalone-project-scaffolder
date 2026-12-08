"""
参考代码片段：飞书互动卡片构建范式
Ref-ID: ref-snippet-feishu-card
"""

from typing import Dict, Any, List

def build_approval_card(
    title: str,
    incident_summary: str,
    target_action: str,
    action_params: Dict[str, Any],
    callback_url: str
) -> Dict[str, Any]:
    """
    构建包含明确审批按钮的飞书交互卡片 JSON，用于高危操作前的人机协同确认。
    """
    fields: List[Dict[str, Any]] = [
        {"is_short": True, "text": {"tag": "lark_md", "content": f"**目标操作:**\n{target_action}"}},
        {"is_short": True, "text": {"tag": "lark_md", "content": f"**状态:**\n⚠️ 等待人工授权"}}
    ]

    param_lines = "\n".join([f"- `{k}`: `{v}`" for k, v in action_params.items()])

    card_json = {
        "config": {"wide_screen_mode": True},
        "header": {
            "title": {"tag": "plain_text", "content": f"【平台高危操作审批】{title}"},
            "template": "orange"
        },
        "elements": [
            {
                "tag": "div",
                "text": {"tag": "lark_md", "content": f"**事件摘要：**\n{incident_summary}"}
            },
            {"tag": "hr"},
            {
                "tag": "div",
                "fields": fields
            },
            {
                "tag": "div",
                "text": {"tag": "lark_md", "content": f"**拟执行参数：**\n{param_lines}"}
            },
            {
                "tag": "action",
                "actions": [
                    {
                        "tag": "button",
                        "text": {"tag": "plain_text", "content": "✅ 批准执行"},
                        "type": "primary",
                        "value": {"action": "approve", "callback": callback_url}
                    },
                    {
                        "tag": "button",
                        "text": {"tag": "plain_text", "content": "❌ 驳回并熔断"},
                        "type": "danger",
                        "value": {"action": "reject", "callback": callback_url}
                    }
                ]
            }
        ]
    }
    return card_json
