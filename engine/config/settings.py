"""
系统环境配置加载模块
"""
import os
from pydantic import BaseModel, Field

class Settings(BaseModel):
    app_name: str = "Ops-Agent-Platform"
    environment: str = os.getenv("APP_ENV", "dev")
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    
    # 消息通知 Webhook
    feishu_webhook_url: str = os.getenv(
        "FEISHU_WEBHOOK_URL",
        "https://open.feishu.cn/open-apis/bot/v2/hook/DEFAULT_MOCK"
    )

settings = Settings()
