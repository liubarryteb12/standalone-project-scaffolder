"""
工具执行网关 (Tool Executor)
职责：拦截 Agent 生成的工具参数，强行执行 Pydantic 校验，拒绝一切不合规传参。
支持工作区路径注入上下文 (input_dir, work_dir, output_dir)。
"""
import logging
from typing import Dict, Any, Optional
from pydantic import ValidationError

from schemas.tool_args import (
    RestartDeploymentArgs,
    SendFeishuNotificationArgs,
    AnalyzeCodeGraphArgs,
    HardcodeScannerArgs,
    LicenseCheckArgs,
    DataTransformArgs,
    ReportRenderArgs
)
from tools.examples.ops.k8s_operator import restart_deployment
from tools.examples.notify.feishu_bot import send_card_message
from tools.dev.code_graph_builder import analyze_project_graph
from tools.dev.hardcode_scanner import scan_codebase
from tools.dev.license_checker import check_license_compliance
from tools.reporting.report_renderer import render_report

logger = logging.getLogger(__name__)

# 注册白名单工具及其对应的 Pydantic 校验 Schema 与底层实现
TOOL_REGISTRY = {
    "ops.k8s_operator.restart_deployment": {
        "schema": RestartDeploymentArgs,
        "func": restart_deployment
    },
    "notify.feishu_bot.send_card_message": {
        "schema": SendFeishuNotificationArgs,
        "func": send_card_message
    },
    "dev.code_graph_builder.analyze_project_graph": {
        "schema": AnalyzeCodeGraphArgs,
        "func": analyze_project_graph
    },
    "dev.hardcode_scanner.scan_codebase": {
        "schema": HardcodeScannerArgs,
        "func": scan_codebase
    },
    "dev.license_checker.check_license": {
        "schema": LicenseCheckArgs,
        "func": check_license_compliance
    },
    "reporting.report_renderer.render_report": {
        "schema": ReportRenderArgs,
        "func": render_report
    }
}

class ToolExecutor:
    @staticmethod
    def execute(tool_name: str, raw_arguments: Dict[str, Any], context: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        受控执行工具：未注册直接拦截，校验失败直接熔断。
        支持从 context 自动注入合规三态路径 (input_dir, work_dir, output_dir)。
        """
        if tool_name not in TOOL_REGISTRY:
            err_msg = f"安全拦截：工具 [{tool_name}] 未在白名单注册，禁止执行！"
            logger.error(err_msg)
            return {"status": "error", "message": err_msg}

        tool_meta = TOOL_REGISTRY[tool_name]
        schema_cls = tool_meta["schema"]
        target_func = tool_meta["func"]

        # 0. 若提供了上下文环境，优先从上下文补齐工作区三态目录
        merged_args = dict(raw_arguments)
        if context:
            for path_key in ("input_dir", "work_dir", "output_dir"):
                if path_key in context and path_key not in merged_args:
                    merged_args[path_key] = context[path_key]

        # 1. 强类型防火墙校验
        try:
            validated_args = schema_cls(**merged_args)
        except ValidationError as e:
            err_msg = f"参数强类型断言失败: {e.errors()}"
            logger.error(f"[{tool_name}] {err_msg}")
            return {
                "status": "validation_error",
                "message": err_msg,
                "raw_args": merged_args
            }

        # 2. 校验通过，调用底层确定性实现
        try:
            result = target_func(**validated_args.model_dump())
            return {"status": "success", "result": result}
        except Exception as e:
            logger.exception(f"[{tool_name}] 执行异常: {e}")
            return {"status": "execution_failed", "error": str(e)}
