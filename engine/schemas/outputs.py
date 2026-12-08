"""
Agent 结构化输出响应约束模型
"""
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field

class AgentDecisionOutput(BaseModel):
    """Agent 完成思考后向调度引擎提交的最终决策包"""
    selected_tool: str = Field(..., description="拟调用的工具名称")
    tool_arguments: Dict[str, Any] = Field(..., description="传递给工具的原始参数")
    reasoning_summary: str = Field(..., description="该决策的核心理由摘要")
    confidence_score: float = Field(..., ge=0.0, le=1.0, description="置信度评分 (0.0 - 1.0)")
    referenced_ids: List[str] = Field(default_factory=list, description="本次决策参考的 reference_id 列表")
