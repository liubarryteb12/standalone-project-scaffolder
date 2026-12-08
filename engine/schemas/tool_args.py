"""
工具入参类型约束模型 (Tool Arguments Schema)
用于在 Agent 尝试调用工具时进行严格的入参防御断言。
"""
from typing import Optional
from pydantic import BaseModel, Field

class RestartDeploymentArgs(BaseModel):
    """容器服务重启工具的入参约束"""
    namespace: str = Field(
        ...,
        pattern=r"^(prod|staging|dev)$",
        description="目标运行环境命名空间，限定 prod, staging, dev"
    )
    deployment_name: str = Field(
        ...,
        pattern=r"^[a-z0-9][a-z0-9-]{1,62}[a-z0-9]$",
        description="目标 Deployment 命名，仅允许小写字母、数字和中划线"
    )
    restart_ratio: float = Field(
        default=0.25,
        ge=0.1,
        le=0.5,
        description="滚动重启比例，安全约束：最小 0.1，最大不得超过 0.5 (50%)"
    )
    reason: str = Field(
        ...,
        min_length=10,
        max_length=200,
        description="必须给出重启理由（不少于10字），用于留痕审计"
    )

class SendFeishuNotificationArgs(BaseModel):
    """飞书消息通知工具的入参约束"""
    webhook_url: Optional[str] = Field(
        default=None,
        description="指定接收群的 Webhook，若缺省则使用系统默认 OnCall 群"
    )
    title: str = Field(..., min_length=2, max_length=100, description="卡片标题")
    content: str = Field(..., min_length=5, description="通知正文 Markdown 格式")
    is_urgent: bool = Field(default=False, description="是否标记为高优先级紧急通知")

class AnalyzeCodeGraphArgs(BaseModel):
    """代码图谱分析工具的入参约束"""
    target_dir: Optional[str] = Field(
        default=".",
        description="待扫描的相对目录路径，默认项目根目录"
    )
    output_format: str = Field(
        default="mermaid",
        pattern=r"^(json|mermaid|summary)$",
        description="图谱输出格式：json, mermaid 或 summary"
    )

class HardcodeScannerArgs(BaseModel):
    """硬编码与脏路径扫描工具入参约束 (stop-wishing check-hardcode)"""
    target_dir: str = Field(default=".", description="待扫描的目标目录")
    exclude_dirs: Optional[list] = Field(default=None, description="需要排除的目录清单")

class LicenseCheckArgs(BaseModel):
    """开源许可证合规审查入参约束"""
    component_name: str = Field(..., min_length=2, description="开源组件、三方库或依赖名称")

class DataTransformArgs(BaseModel):
    """通用数据转换与清洗入参约束"""
    input_dir: str = Field(..., description="只读输入目录 (00_input)")
    work_dir: str = Field(..., description="单内中间态缓存目录 (01_work)")
    output_dir: str = Field(..., description="单内成品交付目录 (02_output)")
    source_file: str = Field(..., description="原始数据文件名")
    filter_nulls: bool = Field(default=True, description="是否过滤空值行")
    output_format: str = Field(default="csv", pattern=r"^(csv|json|parquet)$", description="输出格式")

class ReportRenderArgs(BaseModel):
    """自包含交付报告渲染入参约束"""
    order_id: str = Field(..., description="工单唯一编号")
    category: str = Field(default="通用工程", description="业务类别")
    duration: float = Field(..., ge=0.0, description="任务执行耗时(秒)")
    persona: str = Field(..., description="执行角色名称")
    completed_at: str = Field(..., description="完成时间戳字符串")
    summary_stats: dict = Field(..., description="分析与执行指标集")
    conclusion: str = Field(..., description="结论与核心发现摘要")
    deliverables: list = Field(..., description="交付产物列表")
    output_file_path: str = Field(..., description="HTML 目标输出路径")
