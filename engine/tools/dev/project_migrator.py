"""
项目迁移脚手架生成工具 (tools/dev/project_migrator.py)
用于帮助外部业务、脚本与流水线一键迁移接入本平台。
自动在 tools/, schemas/, skills/, personas/ 中生成规范的工程模版代码。
"""
import os
import sys
import argparse
import logging

logger = logging.getLogger("ProjectMigrator")

SKILL_YAML_TEMPLATE = """name: "{skill_name}"
version: "1.0.0"
status: "stable"
invocation_mode: ["user", "event", "tasklist"]
category: "{category}"
title: "{title}"
description: "{description}"

required_references:
  - "ref-doc-internal-api-std"

allowed_tools:
  - "{tool_identifier}"

exit_criteria:
  - "02_output/ 目录下必须成功生成目标产物且大小 > 0 字节"

verify_commands:
  - "test -f workspace/runs/*/02_output/result.json"

negative_constraints:
  - "严禁在代码区读写客户数据"
  - "严禁脚本内部硬编码外部绝对路径"
"""

PROMPT_MD_TEMPLATE = """# {title} 执行指导提示词

作为本任务的专业执行者，请严格遵循以下纪律：
1. **三态路径规范**：只能在传入的 `work_dir` 生成中间临时文件，并在 `output_dir` 生成最终交付物。
2. **强类型前置校验**：所有参数必须通过 Pydantic 严格校验。
3. **完成前验证**：调用工具执行后，必须验证输出文件是否存在且大小合法。
"""

TOOL_PY_TEMPLATE = '''"""
{title} 确定性执行工具 ({tool_file_path})
"""
import os
import logging
from typing import Dict, Any

logger = logging.getLogger(__name__)

def execute_{action_name}(
    input_dir: str,
    work_dir: str,
    output_dir: str,
    task_param: str = "default_value"
) -> Dict[str, Any]:
    """
    业务逻辑主实现
    """
    logger.info(f"[{action_name}] 开始执行业务逻辑，输入: {{input_dir}}, 工作区: {{work_dir}}, 输出: {{output_dir}}")
    os.makedirs(work_dir, exist_ok=True)
    os.makedirs(output_dir, exist_ok=True)

    # 1. 在此接入您原有项目的业务逻辑、模型推理或数据处理代码
    output_file = os.path.join(output_dir, "result.json")
    with open(output_file, "w", encoding="utf-8") as f:
        f.write('{{"status": "completed", "message": "业务计算成功完成"}}\\n')

    return {{
        "status": "success",
        "output_file": output_file,
        "summary": {{"processed": 1}}
    }}
'''

PERSONA_MD_TEMPLATE = """# {persona_title} 专业工作人格与认知模型

## 角色定位与认知背景
你是专精于 **{domain_desc}** 的专业工程师，具备深厚的领域知识与工程素养。

## 核心思考心智模型
1. **确定性优先**：凡是能用规则和脚本确定的，绝不交给大模型猜测。
2. **三态数据守则**：输入只读、工作缓存、成品交付，严格区分。
3. **可复现性**：确保相同的输入数据与参数在多次运行下产出 100% 一致的结果。

## 绝对红线与行为禁忌
- 严禁在未经前置校验的情况下直接处理未知格式数据。
- 严禁向客户交付未经验证指令跑通的半成品。
"""

class ProjectMigrator:
    @classmethod
    def scaffold(
        cls,
        project_root: str,
        project_name: str,
        category: str = "general",
        title: str = "新迁移业务流水线",
        description: str = "从既有项目迁移进平台的自动化处理工具"
    ) -> Dict[str, str]:
        """为新迁移项目生成全套标准化骨架代码"""
        clean_name = project_name.strip().lower().replace("-", "_")
        tool_dir = os.path.join(project_root, "tools", clean_name)
        skill_dir = os.path.join(project_root, "skills", "stable", clean_name)
        persona_path = os.path.join(project_root, "personas", f"{clean_name}_engineer.md")

        os.makedirs(tool_dir, exist_ok=True)
        os.makedirs(skill_dir, exist_ok=True)

        tool_file = os.path.join(tool_dir, f"{clean_name}_runner.py")
        tool_init = os.path.join(tool_dir, "__init__.py")
        skill_yaml = os.path.join(skill_dir, "skill.yaml")
        skill_prompt = os.path.join(skill_dir, "prompt.md")

        tool_id = f"{clean_name}.{clean_name}_runner.execute_run"

        # 1. 写入工具代码模版
        if not os.path.exists(tool_file):
            with open(tool_file, "w", encoding="utf-8") as f:
                f.write(TOOL_PY_TEMPLATE.format(
                    title=title,
                    tool_file_path=f"tools/{clean_name}/{clean_name}_runner.py",
                    action_name="run"
                ))
        if not os.path.exists(tool_init):
            with open(tool_init, "w", encoding="utf-8") as f:
                f.write('"""包初始化"""\n')

        # 2. 写入技能模版
        if not os.path.exists(skill_yaml):
            with open(skill_yaml, "w", encoding="utf-8") as f:
                f.write(SKILL_YAML_TEMPLATE.format(
                    skill_name=clean_name,
                    category=category,
                    title=title,
                    description=description,
                    tool_identifier=tool_id
                ))
        if not os.path.exists(skill_prompt):
            with open(skill_prompt, "w", encoding="utf-8") as f:
                f.write(PROMPT_MD_TEMPLATE.format(title=title))

        # 3. 写入工作人格
        if not os.path.exists(persona_path):
            with open(persona_path, "w", encoding="utf-8") as f:
                f.write(PERSONA_MD_TEMPLATE.format(
                    persona_title=f"{clean_name.upper()} 专业分析师",
                    domain_desc=description
                ))

        logger.info(f"成功为项目 [{project_name}] 初始化迁移脚手架！")
        return {
            "tool_file": tool_file,
            "skill_yaml": skill_yaml,
            "skill_prompt": skill_prompt,
            "persona_path": persona_path
        }

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="新项目迁入平台脚手架生成器")
    parser.add_argument("--name", required=True, help="项目名称标识，如 my_nlp_task")
    parser.add_argument("--category", default="general", help="业务分类，如 devops, nlp, data, web")
    parser.add_argument("--title", default="新迁移项目流水线", help="项目中文展示标题")
    parser.add_argument("--desc", default="从外部迁移的业务工具", help="项目简要描述")

    args = parser.parse_args()
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    res = ProjectMigrator.scaffold(
        project_root=root,
        project_name=args.name,
        category=args.category,
        title=args.title,
        description=args.desc
    )
    print("\n🎉 项目迁移脚手架生成完毕：")
    for k, v in res.items():
        print(f"  - {k}: {v}")
