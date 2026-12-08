> **阅读提示**：本文档面向未来外部迁移团队，当前基座尚无外部迁移方，按需阅读。

# 外部项目迁入与平台落地全景指南 (MIGRATION.md)

> **平台定位**：通用工业级 AI Agent 自动化运营底座（Ops-Agent-Platform）  
> **核心宗旨**：业务算法即插即用、控制面与数据面物理隔离、零硬编码残留、强类型断言防御、认知友好型一键交付。  
> **适用对象**：准备将既有算法、分析脚本（Python/R/Shell）、数据流水线或运维项目迁移接入本底座的开发团队与算法工程师。

---

## 一、 为什么要把既有项目迁移进本底座？

传统项目在向智能化、自动化接单或生产交付转型时，普遍存在以下四大痛点：
1. **数据与代码混杂**：客户数据到处乱放，容易误删生产脚本或串单；
2. **写死路径与魔法数字**：代码写死 `C:/Users/...` 或历史测试阈值，换个环境就崩溃；
3. **脆弱的黑盒调用**：大模型自由调用工具经常传错参数、无限重试导致死循环或服务雪崩；
4. **交付不可解释**：产物散乱，缺乏对非技术人员（或一线操作员伙伴）友好的极简操作界面。

**迁入本平台后获得的工业级红利**：
* **数据契约隔离 (`workspace/`)**：操作员只需认准 `01_收件箱` 拖入文件，`02_发件箱` 取走交付包，底层自动创建一单一沙箱 (`00_input` 只读锁定 $\rightarrow$ `01_work` 中间缓存 $\rightarrow$ `02_output` 成品交付)。
* **Pydantic 强类型防火墙**：所有模型推理参数、阈值均受强类型模型校验，坏参数 100% 物理熔断拦截。
* **DAG 拓扑编排与断点续跑**：支持 P0 熔断 / P1 降级 / P2 放行，支持任意步骤中断后的无损快速恢复。
* **stop-wishing 研发护栏**：E11/E12 验收与验证指令 1:1 强绑定，静态 AST 扫描杜绝硬编码与明文凭证。
* **认知友好型（Easy-Read）一页纸实操卡**：一线伙伴通过双击桌面 `开始处理订单.bat`，即可一键闭环完成接单、计算、出图与打包。

---

## 二、 外部项目迁入六步标准化 SOP (迁移流程)

```mermaid
flowchart LR
    S1["1. 生成迁移脚手架<br>(project_migrator.py)"] --> S2["2. 搬迁脚本与接入<br>(三态路径注入)"]
    S2 --> S3["3. 定义强类型 Schema<br>(schemas/tool_args.py)"]
    S3 --> S4["4. 编写技能与E11/E12<br>(skills/stable/...)"]
    S4 --> S5["5. 注册工具与路由<br>(ToolRegistry & ROUTER)"]
    S5 --> S6["6. AST 扫描与合规验收<br>(Hardcode & CodeGraph)"]
```

### 第一步：一键初始化项目脚手架
在平台根目录下运行脚手架生成器，自动生成初始目录与模板代码：
```bash
python tools/dev/project_migrator.py --name <你的项目名> --category <业务分类> --title <项目中文名称> --desc <简要描述>
```
*例如迁入一个医学影像分类项目*：
```bash
python tools/dev/project_migrator.py --name medical_imaging --category medical --title "医学影像特征分类" --desc "基于深度学习的CT影像切片自动分类"
```
系统将自动生成：
- `tools/medical_imaging/medical_imaging_runner.py`（算法执行宿主）
- `skills/stable/medical_imaging/skill.yaml`（SOP 规约元数据）
- `skills/stable/medical_imaging/prompt.md`（Agent 执行纪律提示词）
- `personas/medical_imaging_engineer.md`（专属工作人格）

### 第二步：业务算法与脚本搬迁（遵循三态工作区契约）
将你原项目中的核心 Python/R/Shell 处理代码移入 `tools/<你的项目名>/` 目录中。
**工程铁律**：
- 函数或脚本入参必须显式声明并接收 `input_dir`、`work_dir`、`output_dir`；
- **严禁自己拼绝对路径**（如 `C:/Users/...` 或 `/home/...`）；
- 中间临时生成的文件必须写入 `work_dir`；
- 最终需要交付给客户的文件必须写入 `output_dir`。

```python
# 示例：tools/medical_imaging/medical_imaging_runner.py
import os
from typing import Dict, Any

def execute_imaging_analysis(
    input_dir: str,
    work_dir: str,
    output_dir: str,
    confidence_threshold: float = 0.85
) -> Dict[str, Any]:
    # 1. 从 input_dir 读取客户上传的原始切片 (只读)
    # 2. 在 work_dir 存放切片临时特征张量
    # 3. 将最终预测热力图与 CSV 写入 output_dir
    result_csv = os.path.join(output_dir, "prediction_results.csv")
    ...
    return {"status": "success", "result_csv": result_csv}
```

### 第三步：定义 Pydantic 强类型参数约束
在 `schemas/tool_args.py` 中为您新迁入的工具增加参数约束模型：
```python
# 示例：schemas/tool_args.py
from pydantic import BaseModel, Field

class MedicalImagingArgs(BaseModel):
    input_dir: str = Field(..., description="只读输入目录 (00_input)")
    work_dir: str = Field(..., description="中间态缓存目录 (01_work)")
    output_dir: str = Field(..., description="成品交付目录 (02_output)")
    confidence_threshold: float = Field(default=0.85, ge=0.5, le=1.0, description="置信度阈值 (0.5~1.0)")
```

### 第四步：完善技能规约与 E11/E12 验收指令强绑定
编辑 `skills/stable/<你的项目名>/skill.yaml`，严格配置验收标准与机器可跑的验证指令：
```yaml
name: "medical_imaging"
version: "1.0.0"
status: "stable"
invocation_mode: ["user", "tasklist"]
category: "medical"
title: "医学影像特征分类"
description: "自动化切片预处理、特征提取与报告生成"

allowed_tools:
  - "medical_imaging.medical_imaging_runner.execute_imaging_analysis"

exit_criteria:
  - "02_output/prediction_results.csv 必须存在且非空"
  - "02_output/heatmap.png 必须生成且大小大于 10KB"

verify_commands:
  - "test -s workspace/runs/*/02_output/prediction_results.csv"
  - "python -c \"import os; assert os.path.getsize('workspace/runs/*/02_output/heatmap.png') > 10240\""
```

### 第五步：注册工具执行网关与调度路由
1. **在 `core/tool_executor.py` 的 `TOOL_REGISTRY` 注册**：
```python
from schemas.tool_args import MedicalImagingArgs
from tools.medical_imaging.medical_imaging_runner import execute_imaging_analysis

TOOL_REGISTRY["medical.imaging.execute"] = {
    "schema": MedicalImagingArgs,
    "func": execute_imaging_analysis
}
```
2. **在 `ROUTER.yaml` 中配置路由匹配**：
```yaml
rules:
  - id: "route-medical-imaging"
    event_type: "job.medical_imaging"
    target_skill: "skills/stable/medical_imaging"
    priority: "P1"
```

### 第六步：执行预检扫描与单测自省
在正式上线接单前，运行平台自带的扫描工具：
1. **硬编码扫描**：
   ```bash
   python -c "from tools.dev.hardcode_scanner import scan_codebase; print(scan_codebase('tools/<你的项目名>'))"
   ```
   确保返回 `is_clean: True, violations_count: 0`。
2. **循环引用检测**：
   ```bash
   python -c "from tools.dev.code_graph_builder import analyze_project_graph; print(analyze_project_graph('.'))"
   ```
   确保 `circular_warnings: []` 为空。
3. **全量单测**：
   ```bash
   pytest tests/unit
   ```
   确保既有核心单测与新增单测 100% 绿灯。

---

## 三、 客户订单日常自动化流转流程 (一线生产模式)

迁入完成后的日常运营，操作员与算法代码完全隔离：

1. **放单**：将客户数据包放入 `workspace/01_收件箱_放客户文件/<工单号>/`（内含原始数据与可选的 `claim.yaml` 申领单）；
2. **点启动**：双击桌面的 `开始处理订单.bat`（或运行 `python run_order_easy.py`）；
3. **自动建沙箱**：系统自动在 `workspace/runs/<工单号>/` 下建立 `00_input`（原始数据自动只读锁死）、`01_work`、`02_output`；
4. **确定性执行与出图**：经由 `ToolExecutor` 拦截参数校验后调用您的业务代码；
5. **打包交付**：自动将 `02_output/` 下的图表与自包含 `REPORT_RECEIPT.html` 结题报告打包成 `<工单号>_交付包.zip`，放置于 `workspace/02_发件箱_给客户成品/`；
6. **屏幕大字提示**：终端弹出大号绿色提示 🟢，操作员直接拿走压缩包发送客户。

---

## 四、 平台核心治理清单速查表

* 最高宪法：[`governance/CONSTITUTION.md`](../../../governance/CONSTITUTION.md)
* AI 入职纪律：[`AGENT.md`](AGENT.md)
* 范围与禁忌：[`SCOPE.md`](SCOPE.md)
* 统一术语表：[`GLOSSARY.md`](GLOSSARY.md)
* 商用合规许可：[`LICENSES.md`](LICENSES.md)
* 全局导航中枢：[`INDEX.yaml`](INDEX.yaml)
* MVP 版本治理清单：[`governance/MVP_MANIFEST.yaml`](governance/MVP_MANIFEST.yaml)
