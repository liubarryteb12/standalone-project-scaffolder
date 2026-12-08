# 孵化中技能目录 (skills/in-progress/)

本目录用于存放**正在设计、调试或验证中**的实验性技能。

### 准入与晋升守则：
1. **隔离原则**：本目录下的技能**严禁**直接挂载到 `ROUTER.yaml` 的生产路由中。
2. **晋升为 stable 的硬性门槛**：
   - [ ] 具备规范的 `skill.yaml` 与 `prompt.md`。
   - [ ] 明确了 `invocation_mode`（`user` / `model` / `event`）。
   - [ ] 在 `schemas/tool_args.py` 中补齐了工具参数类型断言。
   - [ ] 在 `tests/unit/` 中补充了单元测试并通过。
   - [ ] 在 `tests/eval/test_cases.json` 中加入了基准评测用例且通过率达到 100%。
3. 满足上述所有条件后，由人工评审将其移动至 `skills/stable/` 正式投产。
