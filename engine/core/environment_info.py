"""
运行环境洞察采集器 (Environment Info Collector)
自动收集宿主机 OS、Python 版本、当前工作区路径、Git 分支/提交号与系统资源水位。
让 Agent 始终清楚知道自己“此时此刻在什么物理环境中运行”，杜绝平台命令写错（如在 Windows 写 Linux 命令）。
"""
import os
import sys
import platform
import subprocess
from typing import Dict, Any

class EnvironmentInfo:
    @staticmethod
    def collect() -> Dict[str, Any]:
        info = {
            "os_name": platform.system(),
            "os_release": platform.release(),
            "os_version": platform.version(),
            "architecture": platform.machine(),
            "python_version": sys.version.split()[0],
            "working_directory": os.path.abspath(os.getcwd()),
            "git": EnvironmentInfo._get_git_info()
        }
        return info

    @staticmethod
    def _get_git_info() -> Dict[str, str]:
        try:
            branch = subprocess.check_output(
                ["git", "rev-parse", "--abbrev-ref", "HEAD"],
                stderr=subprocess.DEVNULL,
                text=True, encoding="utf-8", errors="replace"
            ).strip()
            commit = subprocess.check_output(
                ["git", "rev-parse", "--short", "HEAD"],
                stderr=subprocess.DEVNULL,
                text=True, encoding="utf-8", errors="replace"
            ).strip()
            return {"branch": branch, "commit": commit}
        except Exception:
            return {"branch": "unknown", "commit": "unknown"}

    @staticmethod
    def to_markdown() -> str:
        data = EnvironmentInfo.collect()
        return (
            f"- **OS**: {data['os_name']} {data['os_release']} ({data['architecture']})\n"
            f"- **Python**: {data['python_version']}\n"
            f"- **WorkDir**: `{data['working_directory']}`\n"
            f"- **Git**: Branch `{data['git']['branch']}` @ `{data['git']['commit']}`"
        )
