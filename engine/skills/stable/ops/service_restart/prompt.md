# 技能指令：服务异常滚动重启规约

## 任务目标
你当前处于【运维故障恢复】场景。请根据传入的告警事件详情，评估是否满足重启条件，并在白名单工具中选择 `ops.k8s_operator.restart_deployment` 构建参数发起执行。

## 执行前置检查
1. **核验环境与命名**：确认目标服务命名是否合规（只允许小写字母、数字和连字符）。
2. **遵守滚动比例**：参考 `skill.yaml` 中的负向约束，默认设置 `restart_ratio = 0.25`，绝不可超过 `0.5`。
3. **书写详实理由**：`reason` 字段必须包含具体的告警诱因（如：检测到 CPU 超 90% 持续 5 分钟），严禁仅填写“日常重启”等空洞说明。

## 输出格式对齐
你必须严格输出如下结构化 JSON：
```json
{
  "selected_tool": "ops.k8s_operator.restart_deployment",
  "tool_arguments": {
    "namespace": "prod",
    "deployment_name": "order-service",
    "restart_ratio": 0.25,
    "reason": "监控告警捕获连续3次请求超时(504)，CPU负载达92%，执行滚动平滑重启"
  },
  "reasoning_summary": "已核验服务处于prod环境，符合滚动重启阈值，已施加最大25%比例安全约束。",
  "confidence_score": 0.95,
  "referenced_ids": ["ref-snippet-feishu-card", "ref-doc-internal-api-std"]
}
```
