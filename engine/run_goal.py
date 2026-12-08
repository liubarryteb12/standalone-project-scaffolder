"""
/goal 自主长程目标执行入口 (run_goal.py)
用于实现“写一份 spec.md，编译为 TODO 清单，自主长程运行，睡一觉醒来完成交付”。
支持断点唤醒无损续跑、实时 TODO.md 进度打勾与最终交付报告渲染。
"""
import os
import sys
import argparse
import logging

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")

from core.goal_orchestrator import GoalOrchestrator

def main():
    parser = argparse.ArgumentParser(description="/goal 自主目标执行调度器")
    parser.add_argument("--spec", default="spec.md", help="需求规格说明书路径 (默认 spec.md)")
    parser.add_argument("--todo", default="TODO.md", help="动态任务清单路径 (默认 TODO.md)")
    parser.add_argument("--plan-id", default=None, help="目标执行计划 ID (缺省自动按时间戳生成)")
    parser.add_argument("--timeout", type=int, default=28800, help="通宵最大超时秒数 (默认 8 小时)")

    args = parser.parse_args()

    orchestrator = GoalOrchestrator(
        spec_path=args.spec,
        todo_path=args.todo,
        plan_id=args.plan_id,
        timeout_seconds=args.timeout
    )
    result = orchestrator.run()
    if result.get("status") == "success":
        sys.exit(0)
    else:
        sys.exit(1)

if __name__ == "__main__":
    main()
