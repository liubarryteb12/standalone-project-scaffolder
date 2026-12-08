"""
参考代码片段：带指数退避的标准重试装饰器
Ref-ID: ref-snippet-retry-decorator
"""

import time
import functools
import logging
from typing import Tuple, Type, Callable, Any

logger = logging.getLogger(__name__)

def robust_retry(
    max_attempts: int = 3,
    initial_delay: float = 1.0,
    backoff_factor: float = 2.0,
    allowed_exceptions: Tuple[Type[Exception], ...] = (Exception,)
) -> Callable:
    """
    通用重试装饰器：用于包裹容易因网络抖动等偶发原因失败的工具函数。
    
    :param max_attempts: 最大尝试次数（必须 >= 1）
    :param initial_delay: 初次重试等待秒数
    :param backoff_factor: 退避倍数
    :param allowed_exceptions: 触发重试的异常元组
    """
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            attempt = 1
            delay = initial_delay
            while attempt <= max_attempts:
                try:
                    return func(*args, **kwargs)
                except allowed_exceptions as e:
                    if attempt == max_attempts:
                        logger.error(f"[{func.__name__}] 达到最大重试次数 {max_attempts}，操作彻底失败: {e}")
                        raise
                    logger.warning(
                        f"[{func.__name__}] 第 {attempt} 次调用捕获异常: {e}，将在 {delay:.2f} 秒后重试..."
                    )
                    time.sleep(delay)
                    delay *= backoff_factor
                    attempt += 1
            return None
        return wrapper
    return decorator
