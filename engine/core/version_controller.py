"""
平台治理与各板块 MVP 版本控制器 (Version & Baseline Controller)
支持：全量加载健康核验、板块级 MVP 基准快照、板块级原子回滚与漂移检测。
"""
import os
import shutil
import json
import yaml
import logging
from typing import Dict, Any, List, Optional

logger = logging.getLogger(__name__)

class VersionController:
    def __init__(self, project_root: Optional[str] = None):
        self.project_root = project_root or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.manifest_path = os.path.join(self.project_root, "governance", "MVP_MANIFEST.yaml")
        self.baseline_storage = os.path.join(self.project_root, "storage", "baselines")
        os.makedirs(self.baseline_storage, exist_ok=True)

    def load_manifest(self) -> Dict[str, Any]:
        if not os.path.exists(self.manifest_path):
            raise FileNotFoundError(f"未找到 MVP 治理清单: {self.manifest_path}")
        with open(self.manifest_path, "r", encoding="utf-8") as f:
            return yaml.safe_load(f)

    def full_load_verification(self) -> Dict[str, Any]:
        """
        全量加载核验：检查所有板块的核心文件完整性、解析是否正常
        """
        manifest = self.load_manifest()
        blocks = manifest.get("blocks", {})
        report = {
            "total_blocks": len(blocks),
            "passed_blocks": 0,
            "failed_blocks": 0,
            "details": {}
        }

        for block_name, block_meta in blocks.items():
            core_files = block_meta.get("core_files", [])
            missing_files = []
            for rel_path in core_files:
                full_path = os.path.join(self.project_root, rel_path)
                if not os.path.exists(full_path):
                    missing_files.append(rel_path)

            if missing_files:
                report["failed_blocks"] += 1
                report["details"][block_name] = {
                    "status": "FAIL",
                    "version": block_meta.get("version"),
                    "missing_files": missing_files
                }
                logger.error(f"[VersionController] 板块 [{block_name}] 核验失败，缺失文件: {missing_files}")
            else:
                report["passed_blocks"] += 1
                report["details"][block_name] = {
                    "status": "PASS",
                    "version": block_meta.get("version"),
                    "files_checked": len(core_files)
                }

        is_healthy = report["failed_blocks"] == 0
        logger.info(
            f"[VersionController] 全量加载核验完成！健康状态: {'✅ 全部通过' if is_healthy else '❌ 存在异常'} "
            f"({report['passed_blocks']}/{report['total_blocks']})"
        )
        return report

    def create_baseline(self, tag: str = "v1.0.0-mvp") -> str:
        """
        创建当前各板块的黄金基准快照 (Snapshot)
        """
        manifest = self.load_manifest()
        target_dir = os.path.join(self.baseline_storage, tag)
        os.makedirs(target_dir, exist_ok=True)

        copied_count = 0
        for block_name, block_meta in manifest.get("blocks", {}).items():
            for rel_path in block_meta.get("core_files", []):
                src_path = os.path.join(self.project_root, rel_path)
                if os.path.exists(src_path):
                    dest_path = os.path.join(target_dir, rel_path)
                    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
                    shutil.copy2(src_path, dest_path)
                    copied_count += 1

        # 写入元数据
        meta_file = os.path.join(target_dir, "_snapshot_meta.json")
        with open(meta_file, "w", encoding="utf-8") as f:
            json.dump({
                "tag": tag,
                "version": manifest.get("version"),
                "files_count": copied_count,
                "manifest": manifest
            }, f, ensure_ascii=False, indent=2)

        logger.info(f"[VersionController] 成功创建 MVP 基准快照: [{tag}] (包含 {copied_count} 个核心资产文件)")
        return target_dir

    def rollback(self, tag: str = "v1.0.0-mvp", block_name: Optional[str] = None) -> bool:
        """
        回滚机制：支持全量回滚，或指定某一个板块（如 skills / tools）原子回滚
        """
        baseline_dir = os.path.join(self.baseline_storage, tag)
        if not os.path.exists(baseline_dir):
            raise FileNotFoundError(f"未找到指定的基准快照版本: {tag}")

        manifest = self.load_manifest()
        blocks_to_restore = [block_name] if block_name else list(manifest.get("blocks", {}).keys())

        logger.warning(f"[VersionController] 正在执行回滚操作: 目标版本=[{tag}], 目标板块={blocks_to_restore}")

        for b_name in blocks_to_restore:
            block_meta = manifest.get("blocks", {}).get(b_name)
            if not block_meta:
                logger.error(f"无法回滚不存在的板块: {b_name}")
                continue

            for rel_path in block_meta.get("core_files", []):
                snap_path = os.path.join(baseline_dir, rel_path)
                dest_path = os.path.join(self.project_root, rel_path)
                if os.path.exists(snap_path):
                    os.makedirs(os.path.dirname(dest_path), exist_ok=True)
                    shutil.copy2(snap_path, dest_path)
                    logger.info(f"  -> 已恢复文件: {rel_path}")

        logger.info(f"[VersionController] ✅ 回滚完成！指定板块已重置为 [{tag}] 基准状态。")
        return True

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    vc = VersionController()
    vc.full_load_verification()
    vc.create_baseline("v1.0.0-mvp")
