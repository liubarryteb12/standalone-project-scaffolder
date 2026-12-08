"""
VibeCoding 场景入参与三问澄清强类型约束 (schemas/vibe_coding_args.py)
用于拦截凭感觉编程、跳过三问澄清或随意大规模乱改的行为。
"""
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator


class ClarificationRecord(BaseModel):
    """
    编码前强制三问澄清记录 (Clarify Before Coding)
    对应 stop_wishing 核心规约：
    1. 输入与假设：数据格式是什么？是否允许空值？边界值如何？
    2. 影响与边界：本次改动会影响哪些既有模块？是否涉及数据库或只读数据区？
    3. 可量化验收：如何用一条确定性的测试命令或脚本验证本次改动彻底成功？
    """
    task_id: str = Field(..., min_length=1, description="关联的任务/步骤 ID")
    input_assumptions: str = Field(..., min_length=5, description="输入数据假设、格式与空值/极端边界条件")
    boundary_impact: str = Field(..., min_length=5, description="改动影响范围与只读受保护区域边界说明")
    acceptance_command: str = Field(..., min_length=5, description="可量化验证指令 (必须是具体命令，不可为空或纯 pass)")

    @field_validator("acceptance_command")
    @classmethod
    def validate_command_not_trivial(cls, v: str) -> str:
        cleaned = v.strip().lower()
        trivial_patterns = ["pass", "python -c \"pass\"", "python -c 'pass'", "true", "echo ok"]
        if cleaned in trivial_patterns or cleaned == "python -c pass":
            raise ValueError(f"验收指令不能是空洞敷衍的指令 ('{v}')，必须包含真实测试或文件断言！")
        return v


class CodeChangeRequest(BaseModel):
    """
    代码变更请求意图契约 (Minimal Diffs Principle)
    用于在修改代码前声明预估改动规模，防范无边界狂改。
    """
    change_summary: str = Field(..., min_length=3, max_length=200, description="改动核心意图一句话说明")
    affected_files: List[str] = Field(..., min_length=1, description="本次改动拟触碰的文件列表")
    estimated_diff_lines: int = Field(default=0, ge=0, description="预估 diff 差异行数")
    baseline_tag: Optional[str] = Field(default=None, description="变更前已保存的基线快照标签")
