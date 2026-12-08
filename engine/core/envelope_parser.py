"""
多格式分类输入读取解析器 (Format-Classified Envelope Parser)
职责：支持将人类手写的【Markdown中文表单】、运维提交的【YAML配置文件】以及接口传入的【JSON数据包】，
统一分类解析并严谨转化为强类型的 TaskInputEnvelope 对象。
"""
import re
import json
import yaml
import logging
import textwrap
from typing import Dict, Any, Optional
from schemas.envelopes import TaskInputEnvelope

logger = logging.getLogger(__name__)

class EnvelopeParseError(Exception):
    """公文包格式解析异常"""
    pass

class EnvelopeParser:
    @classmethod
    def parse(cls, content: str, format_hint: Optional[str] = None) -> TaskInputEnvelope:
        """
        全能分类解析入口：支持根据文本特征或显式指定格式进行分类提取
        :param content: 原始输入字符串
        :param format_hint: 格式提示："markdown" | "yaml" | "json"，若为 None 则自动探测
        """
        # 注意：必须先 dedent 消除多行字符串公共缩进，再 strip，避免 YAML 缩进错乱
        text = textwrap.dedent(content).strip()
        if not text:
            raise EnvelopeParseError("输入内容为空，无法解析任务申领单！")

        detected_format = format_hint or cls._detect_format(text)
        logger.info(f"[EnvelopeParser] 识别输入格式为: [{detected_format}]")

        try:
            if detected_format == "json":
                raw_dict = cls._parse_json(text)
            elif detected_format == "markdown":
                raw_dict = cls._parse_markdown(text)
            else:
                raw_dict = cls._parse_yaml(text)

            # 通过 Pydantic 进行双语与结构完整性强校验
            envelope = TaskInputEnvelope(**raw_dict)
            logger.info(f"[EnvelopeParser] 成功解析工单 [{envelope.header.order_id}], 类别: [{envelope.header.category}]")
            return envelope
        except Exception as e:
            err_msg = f"分类解析 [{detected_format}] 输入失败: {str(e)}"
            logger.error(err_msg)
            raise EnvelopeParseError(err_msg) from e

    @staticmethod
    def _detect_format(text: str) -> str:
        """根据文本首字符和特征语法自动推导格式分类"""
        if text.startswith("{") and text.endswith("}"):
            return "json"
        # 若包含 Markdown 标题、强调语法或列表破折号，判定为 Markdown 表单
        if re.search(r"^#{1,4}\s+|-\s+\*\*", text, re.MULTILINE):
            return "markdown"
        return "yaml"

    @staticmethod
    def _parse_json(text: str) -> Dict[str, Any]:
        return json.loads(text)

    @staticmethod
    def _parse_yaml(text: str) -> Dict[str, Any]:
        return yaml.safe_load(textwrap.dedent(text))

    @classmethod
    def _parse_markdown(cls, text: str) -> Dict[str, Any]:
        """
        解析人类手写的 Markdown 表单
        支持解析格式：
        - **工单编号**: REQ-001
        - **业务类别**: 运维保障
        - **目标描述**: xxx
        - **目标系统**: yyy
        - **运行环境**: 生产环境
        - **重启比例**: 0.25 (自动收拢进业务参数集)
        """
        # 1. 优先检查 Markdown 中是否嵌套了 yaml 或 json 代码块
        codeblock_match = re.search(r"```(?:yaml|json)?\s*\n(.*?)\n```", text, re.DOTALL)
        if codeblock_match:
            block_content = codeblock_match.group(1).strip()
            if block_content.startswith("{"):
                return json.loads(block_content)
            return yaml.safe_load(textwrap.dedent(block_content))

        # 2. 正则提取键值对形式：- **键名**: 值  或 - 键名: 值
        kv_pairs: Dict[str, Any] = {}
        pattern = r"[-*]?\s*\**([\u4e00-\u9fa5_a-zA-Z0-9]+)\**\s*[:：]\s*(.+)"
        for line in text.splitlines():
            line_str = line.strip()
            if not line_str or line_str.startswith("#"):
                continue
            match = re.match(pattern, line_str)
            if match:
                k = match.group(1).strip()
                v = match.group(2).strip()
                # 简单类型推断 (布尔、浮点、整数)
                v = cls._cast_value(v)
                kv_pairs[k] = v

        # 3. 将平铺的中文键值对重构为标准的四大板块字典（必填项缺省时保持 None 触发 Pydantic 校验）
        header = {
            "工单编号": kv_pairs.get("工单编号") or kv_pairs.get("order_id"),
            "业务类别": kv_pairs.get("业务类别") or kv_pairs.get("category"),
            "紧急程度": kv_pairs.get("紧急程度", kv_pairs.get("priority", "P2_常规")),
            "发起人员": kv_pairs.get("发起人员", kv_pairs.get("initiator", "人类操作员"))
        }

        target = {
            "目标描述": kv_pairs.get("目标描述") or kv_pairs.get("target_desc"),
            "目标系统": kv_pairs.get("目标系统") or kv_pairs.get("target_system"),
            "运行环境": kv_pairs.get("运行环境", kv_pairs.get("environment", "测试环境"))
        }

        constraints = {
            "需要审批": kv_pairs.get("需要审批", kv_pairs.get("require_approval", False)),
            "前置检查": cls._to_list(kv_pairs.get("前置检查", [])),
            "后置断言": cls._to_list(kv_pairs.get("后置断言", []))
        }

        # 剩余非标准字段全量归集到业务参数集 (parameters)
        standard_keys = {
            "工单编号", "order_id", "业务类别", "category", "紧急程度", "priority", "发起人员", "initiator",
            "目标描述", "target_desc", "目标系统", "target_system", "运行环境", "environment",
            "需要审批", "require_approval", "前置检查", "pre_checks", "后置断言", "post_asserts"
        }
        parameters = {k: v for k, v in kv_pairs.items() if k not in standard_keys}

        return {
            "申领头": header,
            "目标与上下文": target,
            "业务参数集": parameters,
            "约束与红线": constraints
        }

    @staticmethod
    def _cast_value(val: str) -> Any:
        """自动推断值的原始数据类型"""
        if val.lower() in ("true", "是", "yes"):
            return True
        if val.lower() in ("false", "否", "no"):
            return False
        # 尝试转数字
        try:
            if "." in val:
                return float(val)
            return int(val)
        except ValueError:
            return val

    @staticmethod
    def _to_list(val: Any) -> list:
        if isinstance(val, list):
            return val
        if isinstance(val, str):
            # 支持以分号或逗号分隔的字符串
            return [item.strip() for item in re.split(r"[,;，；]", val) if item.strip()]
        return []
