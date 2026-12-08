"""
项目级技能管理 CLI (tools/dev/skill_cli.py)

用法示例：
  python tools/dev/skill_cli.py overview
  python tools/dev/skill_cli.py index --json
  python tools/dev/skill_cli.py refresh-index-card
  python tools/dev/skill_cli.py list
  python tools/dev/skill_cli.py find-for-task --task "为订单模块生成 REST API 并加重试"
  python tools/dev/skill_cli.py show --name api_scaffold
  python tools/dev/skill_cli.py validate
  python tools/dev/skill_cli.py sync-index
"""
import os
import sys
import json
import argparse

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from core.skill_manager import SkillManager, SkillValidationError

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass


def main():
    parser = argparse.ArgumentParser(description="项目级技能管理与检索 CLI")
    subparsers = parser.add_subparsers(dest="command", help="子命令")

    subparsers.add_parser(
        "overview",
        help="会话开始先调用，打印紧凑 markdown 技能速览卡，一次掌握全貌（约 400 tokens）",
    )
    p_index = subparsers.add_parser(
        "index",
        help="输出精简机器可读索引，供程序消费（默认 json）",
    )
    p_index.add_argument("--json", action="store_true", help="以 JSON 格式输出精简索引")
    subparsers.add_parser(
        "refresh-index-card",
        help="重新生成 project_skills/SKILL_INDEX.md 技能地图快照",
    )

    p_list = subparsers.add_parser("list", help="列出全部技能（项目级优先）")
    p_list.add_argument("--project-only", action="store_true", help="仅列出项目级技能")

    p_find = subparsers.add_parser("find-for-task", help="按任务描述推荐技能")
    p_find.add_argument("--task", required=True, help="任务描述")

    p_show = subparsers.add_parser("show", help="展示技能元数据与 prompt")
    p_show.add_argument("--name", required=True, help="技能 name")

    subparsers.add_parser("validate", help="全量校验两层技能元数据")

    subparsers.add_parser("sync-index", help="把项目级技能同步登记进 project_skills/INDEX.yaml")

    args = parser.parse_args()
    manager = SkillManager(project_root=PROJECT_ROOT)

    if args.command == "overview":
        print(manager.build_index_card())

    elif args.command == "index":
        if args.json:
            print(json.dumps(manager.build_index_json(), ensure_ascii=False, indent=2))
        else:
            print(manager.build_index_card())

    elif args.command == "refresh-index-card":
        card_path = manager.refresh_index_card()
        print(f"[OK] 已刷新技能速览卡快照: {card_path}")

    elif args.command == "list":
        skills = manager.list_skills(include_global=not args.project_only)
        print(f"\n[技能清单] 共 {len(skills)} 项（项目级优先，同名覆盖全局）:")
        print("-" * 70)
        for s in skills:
            layer = "PROJECT" if s.get("_layer") == "project" else "GLOBAL "
            print(f"- [{layer}] {s.get('name')} | {s.get('title', '')}")
            print(f"  路径: {s.get('_path')} | 状态: {s.get('status', '-')} | 调用: {s.get('invocation_mode', [])}")
            print(f"  说明: {s.get('description', '')}\n")

    elif args.command == "find-for-task":
        results = manager.find_for_task(args.task)
        print(f"\n[任务定向技能推荐] 任务: '{args.task}'")
        print("-" * 70)
        if not results:
            print("  未命中强相关技能，请参照标准工程习惯执行。")
        for s in results:
            layer = "PROJECT" if s.get("_layer") == "project" else "GLOBAL"
            print(f"  -> [{layer}] {s.get('name')} ({s.get('_path')})")
            print(f"     对齐要点: {s.get('description', '')}\n")

    elif args.command == "show":
        try:
            skill = manager.get_skill(args.name)
            if not skill:
                print(f"[未找到] 技能: {args.name}")
                sys.exit(1)
            print(f"\n=== 技能元数据: {args.name} ===")
            for key in ["name", "title", "description", "status", "invocation_mode", "category",
                        "required_references", "allowed_tools", "exit_criteria", "negative_constraints",
                        "_layer", "_path"]:
                if key in skill:
                    print(f"{key}: {skill[key]}")
            print("\n=== prompt.md ===")
            print(manager.load_prompt(args.name))
        except SkillValidationError as e:
            print(f"[错误] {e}")
            sys.exit(1)

    elif args.command == "validate":
        report = manager.validate_all()
        if report["is_valid"]:
            print(
                f"[OK] 技能校验通过：共 {report['total_skills']} 项"
                f"（项目级 {report['project_skills']}，全局 {report['global_skills']}）。"
            )
        else:
            print(f"[FAIL] 技能校验发现 {len(report['issues'])} 项问题:")
            for issue in report["issues"]:
                print(f"  - {issue}")
            sys.exit(1)

    elif args.command == "sync-index":
        result = manager.sync_project_index()
        print(f"[OK] 已同步项目级技能索引: {result['index_path']}（{result['registered']} 项）")
        print(f"[OK] 已刷新技能速览卡快照: {result['card_path']}")

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
