"""
兼容导入别名：已内聚合并至 core/fsm_checkpoint.py
别名文件，权威实现在 fsm_checkpoint/tasklist，计划于 v2.1 移除。
"""
from core.fsm_checkpoint import TaskStatus, StateMachine

__all__ = ["TaskStatus", "StateMachine"]
