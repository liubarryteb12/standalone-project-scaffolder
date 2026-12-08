"""
通用数据合规与脏数据前置熔断器 (tools/dev/data_validator.py)
职责：
1. 0 字节空文件检测与 P0 熔断；
2. 缺失必填主键或重复主键熔断；
3. 脏数据拦截，消除大模型“盲目假设输入数据总是完美”的幻觉。
"""
import os
import pandas as pd


class DirtyDataBlockerError(Exception):
    """P0 脏数据前置熔断异常"""
    pass


class DataValidator:
    @staticmethod
    def validate_csv(file_path: str, key_column: str = None) -> dict:
        """
        校验 CSV 数据文件合法性，发现脏数据立即熔断
        """
        if not os.path.exists(file_path):
            raise DirtyDataBlockerError(f"文件不存在: {file_path}")
        
        if os.path.getsize(file_path) == 0:
            raise DirtyDataBlockerError("输入文件为 0 字节空文件，触发 P0 级前置熔断")
        
        try:
            df = pd.read_csv(file_path)
        except Exception as e:
            raise DirtyDataBlockerError(f"CSV 格式解析失败: {e}")
        
        if key_column:
            if key_column not in df.columns:
                raise DirtyDataBlockerError(f"缺失必填主键列: {key_column}")
            if df[key_column].duplicated().any():
                raise DirtyDataBlockerError(f"主键列 [{key_column}] 存在重复值，触发 P0 级前置熔断")
        else:
            if df.index.duplicated().any():
                raise DirtyDataBlockerError("存在重复索引行，触发 P0 级前置熔断")
        
        return {
            "status": "VALID",
            "total_rows": len(df),
            "columns": list(df.columns)
        }
