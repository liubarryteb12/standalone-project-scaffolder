"""
框架漂移体检 (tools/dev/doctor.py)

只读检测：对比 .scaffold_manifest.json 里记录的哈希，报告框架托管文件是否被改动或丢失。
默认只提示、不覆盖、退出码 0；加 --strict 才在发现漂移时返回 1，供 CI 使用。
"""
import argparse
import hashlib
import json
import os
import sys

if sys.platform == "win32":
    try:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    except Exception:
        pass

MANIFEST_NAME = ".scaffold_manifest.json"


def sha256_file(path):
    digest = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            digest.update(chunk)
    return digest.hexdigest()


def load_manifest(root):
    path = os.path.join(root, MANIFEST_NAME)
    if not os.path.isfile(path):
        return None
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def check(root):
    """返回体检结果，不写任何文件。"""
    root = os.path.abspath(root)
    manifest = load_manifest(root)
    if manifest is None:
        return {
            "status": "no-manifest",
            "root": root,
            "skill_version": None,
            "missing": [],
            "modified": [],
            "checked": 0,
        }

    missing, modified = [], []
    files = manifest.get("files", {})
    for rel, expected in sorted(files.items()):
        full = os.path.join(root, *rel.split("/"))
        if not os.path.isfile(full):
            missing.append(rel)
            continue
        if sha256_file(full) != expected:
            modified.append(rel)

    status = "drift" if (missing or modified) else "clean"
    return {
        "status": status,
        "root": root,
        "skill_version": manifest.get("skill_version"),
        "mode": manifest.get("mode"),
        "created_at": manifest.get("created_at"),
        "missing": missing,
        "modified": modified,
        "checked": len(files),
    }


def main():
    parser = argparse.ArgumentParser(description="框架漂移体检（只读，不覆盖）")
    parser.add_argument("--root", default=".", help="项目根目录，默认当前目录")
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    parser.add_argument("--strict", action="store_true", help="发现漂移时返回退出码 1")
    parser.add_argument("--current-version", default=None, help="当前技能版本，用于提示框架是否已更新")
    args = parser.parse_args()

    result = check(args.root)
    if args.current_version:
        result["current_version"] = args.current_version

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"[doctor] root: {result['root']}")
        if result["status"] == "no-manifest":
            print("  未找到 .scaffold_manifest.json：该项目可能不是本脚手架生成的，或清单被删除。")
            print("  跳过漂移检测。")
        else:
            print(f"  技能版本: {result['skill_version']}  模式: {result.get('mode')}")
            print(f"  托管文件: {result['checked']} 个")
            if result["modified"]:
                print(f"  已改动 ({len(result['modified'])}):")
                for rel in result["modified"]:
                    print(f"    - {rel}")
            if result["missing"]:
                print(f"  已丢失 ({len(result['missing'])}):")
                for rel in result["missing"]:
                    print(f"    - {rel}")
            if result["status"] == "clean":
                print("  结论: 与打桩清单一致，无漂移。")
            else:
                print("  结论: 存在漂移。doctor 只提示不覆盖，请自行判断是保留定制还是回退。")
            if args.current_version and args.current_version != result["skill_version"]:
                print(f"  提示: 当前技能版本 {args.current_version} 与项目记录 {result['skill_version']} 不同，可考虑重建或手工对照迁移。")

    if args.strict and result["status"] not in ("clean", "no-manifest"):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
