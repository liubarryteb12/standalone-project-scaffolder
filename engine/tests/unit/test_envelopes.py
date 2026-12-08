"""
单测：中文统一输入/输出公文包与分类解析器测试
"""
import os
import sys
import pytest

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from schemas.envelopes import TaskInputEnvelope, TaskOutputEnvelope, OutputHeader, OutputMetrics, DeliverableItem
from core.envelope_parser import EnvelopeParser, EnvelopeParseError

def test_parse_yaml_chinese_envelope():
    """测试解析纯中文 YAML 格式的任务申领单"""
    yaml_content = """
    申领头:
      工单编号: "REQ-YAML-001"
      业务类别: "运维保障"
      紧急程度: "P1_高危"
      发起人员: "tester"
    目标与上下文:
      目标描述: "线上订单服务超时滚动重启"
      目标系统: "order-service"
      运行环境: "生产环境"
    业务参数集:
      重启比例: 0.25
      诱因: "CPU超载"
    约束与红线:
      需要审批: true
      前置检查: ["可用节点大于3"]
      后置断言: ["健康检查200"]
    """
    envelope = EnvelopeParser.parse(yaml_content, format_hint="yaml")
    
    assert envelope.header.order_id == "REQ-YAML-001"
    assert envelope.header.category == "运维保障"
    assert envelope.target.environment == "生产环境"
    assert envelope.parameters["重启比例"] == 0.25
    assert envelope.constraints.require_approval is True
    assert "可用节点大于3" in envelope.constraints.pre_checks

def test_parse_markdown_form_envelope():
    """测试解析人类在对话框常用的 Markdown 中文表单"""
    markdown_content = """
    ### 【任务申领单】
    - **工单编号**: REQ-MD-002
    - **业务类别**: 数据工程
    - **紧急程度**: P0_紧急阻塞
    - **发起人员**: 张三
    - **目标描述**: 执行数据集清洗与转换分析
    - **目标系统**: data-pipeline
    - **运行环境**: 测试环境
    - **批次编号**: BATCH_001
    - **过滤阈值**: 30
    - **需要审批**: false
    - **前置检查**: 原始数据文件存在且非空, 内存配额大于16G
    - **后置断言**: 目标数据文件生成且校验通过
    """
    envelope = EnvelopeParser.parse(markdown_content)
    
    assert envelope.header.order_id == "REQ-MD-002"
    assert envelope.header.category == "数据工程"
    assert envelope.header.priority == "P0_紧急阻塞"
    assert envelope.target.target_system == "data-pipeline"
    # 动态参数自动收拢
    assert envelope.parameters["批次编号"] == "BATCH_001"
    assert envelope.parameters["过滤阈值"] == 30
    assert envelope.constraints.require_approval is False
    assert len(envelope.constraints.pre_checks) == 2

def test_parse_json_envelope():
    """测试解析第三方系统传输的纯中文键名 JSON"""
    json_content = """{
      "申领头": {
        "工单编号": "REQ-JSON-003",
        "业务类别": "架构巡检",
        "紧急程度": "P2_常规",
        "发起人员": "ci-bot"
      },
      "目标与上下文": {
        "目标描述": "分析全工程代码拓扑依赖",
        "目标系统": "ops-platform",
        "运行环境": "测试环境"
      },
      "业务参数集": {
        "输出格式": "mermaid"
      },
      "约束与红线": {
        "需要审批": false
      }
    }"""
    envelope = EnvelopeParser.parse(json_content)
    assert envelope.header.order_id == "REQ-JSON-003"
    assert envelope.parameters["输出格式"] == "mermaid"

def test_output_receipt_export_markdown():
    """测试输出交付回执单并导出母语 Markdown 报告"""
    receipt = TaskOutputEnvelope(
        header=OutputHeader(
            order_id="REQ-YAML-001",
            status="成功完成",
            duration_seconds=1.85
        ),
        conclusion="order-service 滚动平滑重启成功，全部新副本均通过健康探针，SLA 100% 保障。",
        deliverables=[
            DeliverableItem(name="滚动更新日志", type="文本日志", path_or_url="storage/logs/audit_trail.jsonl"),
            DeliverableItem(name="服务依赖拓扑图", type="Mermaid图谱", path_or_url="docs/arch.md")
        ],
        metrics=OutputMetrics(
            active_persona="高可用架构与站点可靠性专家 (SRE)",
            tools_called=["ops.k8s_operator.restart_deployment"],
            tokens_consumed=380
        ),
        next_steps=[
            "监控未来1小时CPU利用率走势",
            "排查上游流量激增是否来自突发批处理作业"
        ]
    )

    md_report = receipt.to_markdown()
    assert "【任务交付回执单】(REQ-YAML-001)" in md_report
    assert "**成功完成**" in md_report
    assert "order-service 滚动平滑重启成功" in md_report
    assert "storage/logs/audit_trail.jsonl" in md_report
    assert "高可用架构与站点可靠性专家 (SRE)" in md_report

def test_invalid_input_throws_parse_error():
    """测试缺少必填字段时正确阻断"""
    bad_content = """
    - **业务类别**: 运维保障
    """
    with pytest.raises(EnvelopeParseError):
        EnvelopeParser.parse(bad_content)
