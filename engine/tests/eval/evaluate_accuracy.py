"""
防能力退化回归评测脚本 (Evaluation Benchmark)
检测 Prompt 或规约变更后，Agent 在黄金测试集上的工具决策准确率。
"""
import os
import sys
import json
import logging

# 确保项目根路径进入 sys.path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

from core.dispatcher import Dispatcher

logger = logging.getLogger(__name__)

def run_eval():
    base_dir = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    test_cases_path = os.path.join(base_dir, "tests", "eval", "test_cases.json")
    
    with open(test_cases_path, "r", encoding="utf-8") as f:
        cases = json.load(f)
        
    dispatcher = Dispatcher()
    passed = 0
    total = len(cases)
    
    print(f"==================================================")
    print(f" 开始执行 Agent 规约与路由评测集 (共 {total} 例)")
    print(f"==================================================")
    
    for case in cases:
        case_id = case["case_id"]
        event = case["input_event"]
        matched = dispatcher.dispatch(event["event_type"], event["payload"])
        
        if matched is not None:
            print(f"✅ [{case_id}] 成功命中规约: {matched['target_skill']}")
            passed += 1
        else:
            print(f"❌ [{case_id}] 路由丢失，无法匹配任何规约！")
            
    accuracy = (passed / total) * 100
    print(f"\n评测完成！准确率: {accuracy:.1f}% ({passed}/{total})")
    assert accuracy == 100.0, "评测未达标，存在未覆盖的场景！"

if __name__ == "__main__":
    run_eval()
