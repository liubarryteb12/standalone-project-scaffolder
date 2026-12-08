"""
参考资产与项目规范索引 CLI 工具 (tools/dev/reference_cli.py)
用于人类与 AI Agent 查询、检索、注册与核验工作区规范索引。
用法示例：
  python tools/dev/reference_cli.py list
  python tools/dev/reference_cli.py search --keyword retry
  python tools/dev/reference_cli.py find-for-task --task "编写接口脚手架并添加重试"
  python tools/dev/reference_cli.py register --id ref-doc-demo --category doc --path references/docs/demo.md --title "演示规范" --desc "说明"
  python tools/dev/reference_cli.py validate
"""
import os
import sys
import argparse
import json

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

if sys.platform == "win32":
    # 控制台默认 GBK，直接打印 ✅ 会抛 UnicodeEncodeError 并让验收命令非零退出
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

from core.reference_manager import ReferenceManager, ReferenceRegistrationError


def main():
    parser = argparse.ArgumentParser(description="参考资产与规范索引中枢 CLI")
    subparsers = parser.add_subparsers(dest="command", help="子命令")

    # list
    p_list = subparsers.add_parser("list", help="列出所有已登记的参考资产与规范")
    p_list.add_argument("--category", choices=["doc", "snippet", "project"], help="按类型过滤")

    # search
    p_search = subparsers.add_parser("search", help="根据关键词或标签检索规范")
    p_search.add_argument("--keyword", "-k", help="搜索关键词")
    p_search.add_argument("--tag", "-t", help="搜索标签")

    # find-for-task
    p_task = subparsers.add_parser("find-for-task", help="根据任务描述自动推荐需阅读的规范")
    p_task.add_argument("--task", required=True, help="任务描述文本")

    # register
    p_reg = subparsers.add_parser("register", help="注册新的规范或参考资产")
    p_reg.add_argument("--id", required=True, help="规范唯一 ID (如 ref-doc-finance-rules)")
    p_reg.add_argument("--category", required=True, choices=["doc", "snippet", "project"], help="分类")
    p_reg.add_argument("--path", required=True, help="相对物理路径")
    p_reg.add_argument("--title", required=True, help="规范标题")
    p_reg.add_argument("--desc", required=True, help="面向 AI 的用途描述")
    p_reg.add_argument("--tags", nargs="*", default=[], help="适用标签列表")

    # validate
    subparsers.add_parser("validate", help="全量核验所有索引条目的物理可寻址性")

    args = parser.parse_args()
    manager = ReferenceManager()

    if args.command == "list":
        refs = manager.list_references(category=args.category)
        print(f"\n📋 【已登记参考资产与规范清单】(共 {len(refs)} 项):")
        print("-" * 64)
        for r in refs:
            tags_str = f" [标签: {', '.join(r.get('applicable_tags', []))}]" if r.get('applicable_tags') else ""
            print(f"- [{r.get('category').upper()}] {r.get('id')}: {r.get('title')}{tags_str}")
            print(f"  路径: {r.get('path')}")
            print(f"  说明: {r.get('description')}\n")

    elif args.command == "search":
        results = manager.search(keyword=args.keyword, tag=args.tag)
        print(f"\n🔍 【检索结果】(命中 {len(results)} 项):")
        print("-" * 64)
        for r in results:
            print(f"- {r.get('id')}: {r.get('title')} ({r.get('path')})")

    elif args.command == "find-for-task":
        results = manager.find_specs_for_task(args.task)
        print(f"\n💡 【根据任务推荐的参考规范】(任务: '{args.task}'):")
        print("-" * 64)
        if not results:
            print("  未找到直接强相关的预置规范，请参照标准工程习惯执行。")
        else:
            for r in results:
                print(f"👉 建议通读: [{r.get('id')}] {r.get('title')}")
                print(f"   物理路径: {r.get('path')}")
                print(f"   对齐要点: {r.get('description')}\n")

    elif args.command == "register":
        try:
            entry = manager.register(
                ref_id=args.id,
                category=args.category,
                path=args.path,
                title=args.title,
                description=args.desc,
                applicable_tags=args.tags
            )
            print(f"✅ 成功登记规范: {entry['id']} -> {entry['path']}")
        except ReferenceRegistrationError as e:
            print(f"❌ 注册失败: {str(e)}")
            sys.exit(1)

    elif args.command == "validate":
        res = manager.validate_all()
        if res["is_valid"]:
            print(f"✅ 索引全量验证通过！共 {res['total_references']} 项资产，全部物理存在且可寻址。")
        else:
            print(f"❌ 索引存在幽灵条目 ({len(res['errors'])} 项错误):")
            for err in res["errors"]:
                print(f"  - {err}")
            sys.exit(1)

    else:
        parser.print_help()


if __name__ == "__main__":
    main()
