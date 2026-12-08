"""
中文母语友好型输入/输出公文包契约 (Chinese-Native Input & Output Envelopes)
定义标准化的【任务申领单】(输入) 与【交付回执单】(输出)。
基于 Pydantic v2 别名体系，原生兼容中文键名与英文代码属性双向无损互转。
"""
from typing import Dict, Any, List, Optional
from datetime import datetime
from pydantic import BaseModel, Field, ConfigDict

# =====================================================================
# 一、 输入契约：【任务申领单 / 输入公文包】
# =====================================================================

class InputHeader(BaseModel):
    """工单头信息"""
    model_config = ConfigDict(populate_by_name=True)

    order_id: str = Field(..., alias="工单编号", description="工单唯一编号，如 REQ-20261108-001")
    category: str = Field(..., alias="业务类别", description="业务分类：运维保障 | 研发构建 | 数据工程 | 架构巡检")
    priority: str = Field(default="P2_常规", alias="紧急程度", description="P0_紧急阻塞 | P1_高危 | P2_常规 | P3_低优先级")
    initiator: str = Field(default="system", alias="发起人员", description="任务发起人姓名或系统来源")

class InputTarget(BaseModel):
    """目标与运行环境上下文"""
    model_config = ConfigDict(populate_by_name=True)

    target_desc: str = Field(..., alias="目标描述", description="清晰简明的高层目标陈述")
    target_system: str = Field(..., alias="目标系统", description="目标服务名、模块名或应用代号")
    environment: str = Field(default="测试环境", alias="运行环境", description="生产环境 | 预发环境 | 测试环境")

class InputConstraints(BaseModel):
    """约束与红线规则"""
    model_config = ConfigDict(populate_by_name=True)

    require_approval: bool = Field(default=False, alias="需要审批", description="执行前是否必须经由人工二次确认")
    pre_checks: List[str] = Field(default_factory=list, alias="前置检查", description="启动前必须满足的前置物理准入条件")
    post_asserts: List[str] = Field(default_factory=list, alias="后置断言", description="完成后必须通过的退出判定标准")

class TaskInputEnvelope(BaseModel):
    """
    【标准任务申领单】全量模型
    外部输入（不管是 YAML、JSON 还是 Markdown 表单）统一格式化为此结构。
    """
    model_config = ConfigDict(populate_by_name=True)

    header: InputHeader = Field(..., alias="申领头")
    target: InputTarget = Field(..., alias="目标与上下文")
    parameters: Dict[str, Any] = Field(default_factory=dict, alias="业务参数集", description="专属于具体任务的动态入参")
    constraints: InputConstraints = Field(default_factory=InputConstraints, alias="约束与红线")

    def to_chinese_dict(self) -> Dict[str, Any]:
        """导出纯中文键名的字典表示"""
        return self.model_dump(by_alias=True)


# =====================================================================
# 二、 输出契约：【交付回执单 / 输出成果包】
# =====================================================================

class OutputHeader(BaseModel):
    """回执头信息"""
    model_config = ConfigDict(populate_by_name=True)

    order_id: str = Field(..., alias="工单编号")
    status: str = Field(..., alias="执行状态", description="成功完成 | 部分降级 | 拦截熔断 | 等待审批")
    duration_seconds: float = Field(..., alias="执行耗时秒")
    completed_at: str = Field(default_factory=lambda: datetime.now().strftime("%Y-%m-%d %H:%M:%S"), alias="完成时间")

class DeliverableItem(BaseModel):
    """单个交付产物条目"""
    model_config = ConfigDict(populate_by_name=True)

    name: str = Field(..., alias="产物名称")
    type: str = Field(..., alias="产物类型", description="文本日志 | 结构化数据 | 配置文件 | Mermaid图谱 | 分析报告")
    path_or_url: str = Field(..., alias="存储路径", description="本地相对路径或可访问的外部链接")

class OutputMetrics(BaseModel):
    """审计与运行度量"""
    model_config = ConfigDict(populate_by_name=True)

    active_persona: str = Field(..., alias="激活人格")
    tools_called: List[str] = Field(default_factory=list, alias="调用工具")
    tokens_consumed: int = Field(default=0, alias="消耗Token")

class TaskOutputEnvelope(BaseModel):
    """
    【标准交付回执单】全量模型
    AI 任务完成后的唯一标准化交付物，下游系统或人类可结构化提取。
    """
    model_config = ConfigDict(populate_by_name=True)

    header: OutputHeader = Field(..., alias="回执头")
    conclusion: str = Field(..., alias="结论摘要")
    deliverables: List[DeliverableItem] = Field(default_factory=list, alias="交付产物清单")
    metrics: OutputMetrics = Field(..., alias="审计与度量")
    next_steps: List[str] = Field(default_factory=list, alias="后续建议")

    def to_chinese_dict(self) -> Dict[str, Any]:
        """导出纯中文键名的字典表示"""
        return self.model_dump(by_alias=True)

    def to_markdown(self) -> str:
        """导出排版精美、母语直观的 Markdown 呈现报告"""
        deliverable_rows = "\n".join([
            f"| {d.name} | {d.type} | `{d.path_or_url}` |" for d in self.deliverables
        ]) or "| 无交付外部文件 | - | - |"

        next_steps_str = "\n".join([f"- {step}" for step in self.next_steps]) or "- 无后续特殊行动。"
        tools_str = ", ".join(self.metrics.tools_called) or "无"

        return f"""# 【任务交付回执单】({self.header.order_id})

- **执行状态**: **{self.header.status}**
- **执行耗时**: {self.header.duration_seconds:.2f} 秒
- **完成时间**: {self.header.completed_at}
- **激活专业角色**: {self.metrics.active_persona}

---

### 一、 结论摘要
{self.conclusion}

---

### 二、 交付产物清单
| 产物名称 | 产物类型 | 存储路径 / 链接 |
| :--- | :--- | :--- |
{deliverable_rows}

---

### 三、 执行度量与审计
- **调用工具清单**: `{tools_str}`
- **模型 Token 消耗**: {self.metrics.tokens_consumed}

---

### 四、 后续与改进建议
{next_steps_str}
"""
