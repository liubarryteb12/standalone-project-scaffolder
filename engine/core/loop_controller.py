"""
自治闭环与收敛控制器 (Loop Controller)
负责管理自治循环（如：分析 -> 执行 -> 校验 -> 未通过自修正）。
设置硬性最大迭代次数 (max_iterations)，彻底防止死循环与 Token 无底洞消耗。
"""
import os
import sys
import time
import signal
import logging
import subprocess
from typing import Callable, Any, Dict, Optional, List

logger = logging.getLogger(__name__)

class LoopExceededMaxIterationsError(Exception):
    pass

class LoopTimeoutError(Exception):
    pass

class LoopExceededMaxRetriesError(Exception):
    pass

class LoopController:
    def __init__(
        self,
        loop_name: str,
        max_iterations: int = 5,
        timeout_seconds: float = 300.0,
        max_retries: int = 3
    ):
        self.loop_name = loop_name
        self.max_iterations = max_iterations
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self.current_iteration = 0
        self.current_retries = 0
        self.start_time = 0.0

    def start(self) -> None:
        self.current_iteration = 0
        self.current_retries = 0
        self.start_time = time.time()
        logger.info(
            f"[Loop:{self.loop_name}] 循环控制器启动: 最大迭代次数={self.max_iterations}, "
            f"超时限制={self.timeout_seconds}s"
        )

    @property
    def elapsed_time(self) -> float:
        return (time.time() - self.start_time) if self.start_time > 0 else 0.0

    def record_retry(self, reason: str = "") -> int:
        """记录一次重试并在触及上限时触发熔断"""
        self.current_retries += 1
        if self.current_retries > self.max_retries:
            err = f"[Loop:{self.loop_name}] 超过最大重试次数 ({self.max_retries})，最后原因: {reason}"
            logger.critical(err)
            raise LoopExceededMaxRetriesError(err)
        logger.warning(f"[Loop:{self.loop_name}] 触发第 {self.current_retries}/{self.max_retries} 次重试: {reason}")
        return self.current_retries

    def next_iteration(self) -> int:
        self.current_iteration += 1
        elapsed = time.time() - self.start_time

        if elapsed > self.timeout_seconds:
            err = f"[Loop:{self.loop_name}] 超过最大执行时限 ({self.timeout_seconds}s)，已耗时 {elapsed:.2f}s！"
            logger.critical(err)
            raise LoopTimeoutError(err)

        if self.current_iteration > self.max_iterations:
            err = (
                f"[Loop:{self.loop_name}] 触及最大循环迭代上限 ({self.max_iterations})！"
                f"任务未能在规定步数内收敛，触发紧急熔断拦截！"
            )
            logger.critical(err)
            raise LoopExceededMaxIterationsError(err)

        logger.info(f"[Loop:{self.loop_name}] 进入第 {self.current_iteration}/{self.max_iterations} 轮自治循环...")
        return self.current_iteration

    @staticmethod
    def kill_process_group(pid: int) -> bool:
        """
        进程组连根强杀（4 Argon 第 74 轮 Q2 终审裁定）
        单纯 kill 顶层进程会导致派生的子孙进程沦为孤儿继续消耗算力。
        Windows 平台调用 taskkill /F /T /PID；POSIX 平台调用 os.killpg。
        """
        if not pid:
            return False
        if sys.platform == "win32":
            try:
                subprocess.run(
                    ["taskkill", "/F", "/T", "/PID", str(pid)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    check=False
                )
                return True
            except Exception as e:
                logger.error(f"[LoopController] taskkill 强杀失败: {e}")
                return False
        else:
            try:
                pgid = os.getpgid(pid)
                os.killpg(pgid, signal.SIGKILL)
                return True
            except Exception as e:
                logger.error(f"[LoopController] killpg 强杀失败: {e}")
                return False

    def run_process_tree(
        self,
        cmd: List[str],
        timeout_seconds: Optional[float] = None,
        cwd: Optional[str] = None,
        env: Optional[Dict[str, str]] = None
    ) -> subprocess.CompletedProcess:
        """启动带独立进程组的子进程，超时触发连根强杀"""
        timeout = timeout_seconds or self.timeout_seconds
        extra_kwargs = {}
        if sys.platform == "win32":
            extra_kwargs["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
        else:
            extra_kwargs["start_new_session"] = True

        proc = subprocess.Popen(
            cmd,
            cwd=cwd,
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True, encoding="utf-8", errors="replace",
            **extra_kwargs
        )
        try:
            stdout, stderr = proc.communicate(timeout=timeout)
            return subprocess.CompletedProcess(
                args=cmd,
                returncode=proc.returncode,
                stdout=stdout,
                stderr=stderr
            )
        except subprocess.TimeoutExpired:
            logger.critical(f"[LoopController] 子进程执行超过 {timeout}s，正在连根强杀进程组 (PID: {proc.pid})")
            self.kill_process_group(proc.pid)
            raise LoopTimeoutError(f"命令执行超时 ({timeout}s)，进程组已连根强杀")
