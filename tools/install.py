"""跨项目安装「Zhiyan Writer」中文写作 Skill。仅使用 Python 3.10+ 标准库。"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import stat
import sys
import tempfile
import time


NAME = "chinese-writing-director"
SOURCE = Path(__file__).absolute().parents[1] / NAME
MARKER = ".cwd-install.json"
BACKUPS = f".{NAME}-backups"


def inspect_path(path):
    """lstat 可以识别悬空链接。Windows 还要拒绝目录联接等重分析点。"""
    try:
        info = path.lstat()
    except FileNotFoundError:
        return None
    if stat.S_ISLNK(info.st_mode) or (
        os.name == "nt" and info.st_file_attributes & stat.FILE_ATTRIBUTE_REPARSE_POINT
    ):
        raise ValueError(f"请使用真实路径，发现链接或重分析点 {path}")
    if stat.S_ISREG(info.st_mode):
        if info.st_nlink != 1:
            raise ValueError(f"发现硬链接 {path}")
    elif not stat.S_ISDIR(info.st_mode):
        raise ValueError(f"不支持特殊文件 {path}")
    return info


def absolute(path):
    path = path.expanduser().absolute()
    for part in [*reversed(path.parents), path]:
        inspect_path(part)
    return path.resolve()


def cache(name):
    return name == "__pycache__" or name.endswith((".pyc", ".pyo"))


def fingerprint(root, *, source=False):
    """同时核查目录、文件名与字节内容。先查链接再进入子目录。"""
    entries = []

    def scan(folder):
        for item in sorted(folder.iterdir(), key=lambda p: p.name):
            info = inspect_path(item)
            if info is None:
                raise ValueError(f"检查期间文件消失 {item}")
            if source and cache(item.name):
                continue
            if item == root / MARKER:
                if source or not stat.S_ISREG(info.st_mode):
                    raise ValueError(f"安装标记冲突 {item}")
                continue
            rel = item.relative_to(root).as_posix()
            if stat.S_ISDIR(info.st_mode):
                entries.append((rel, None))
                scan(item)
            else:
                entries.append((rel, hashlib.sha256(item.read_bytes()).hexdigest()))

    scan(root)
    return hashlib.sha256(json.dumps(entries, ensure_ascii=True).encode()).hexdigest()


def receipt(target, digest):
    data = {"installer": f"{NAME}/1", "path": str(target), "sha256": digest}
    return (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode()


def verify(target):
    record = target / MARKER
    if not inspect_path(target) or not inspect_path(record) or not record.is_file():
        raise ValueError(f"未找到本工具管理的安装，拒绝更改 {target}")
    digest = fingerprint(target)
    if record.read_bytes() != receipt(target, digest):
        raise ValueError(f"安装位置、标记或文件有改动，已保留原目录 {target}")
    return digest


def publish(stage, target):
    if inspect_path(target):
        raise ValueError(f"目标已存在，拒绝覆盖 {target}")
    stage.rename(target)


def deploy(command, skills_dir):
    src = absolute(SOURCE)
    parent = absolute(skills_dir)
    target = parent / NAME
    backups = parent.parent / BACKUPS
    if parent == parent.parent or any(
        a.is_relative_to(b) or b.is_relative_to(a)
        for a, b in [(src, parent), (src, backups), (parent, backups)]
    ):
        raise ValueError("源码、技能目录和备份目录必须彼此独立，请检查 --skills-dir")
    if command == "install" and inspect_path(target):
        raise ValueError(f"目标已存在，拒绝覆盖 {target}")
    old = verify(target) if command != "install" else None
    current = fingerprint(src, source=True)
    entry = (src / "SKILL.md").read_text(encoding="utf-8-sig")
    if not re.search(rf"(?m)^name:\s*['\"]?{NAME}['\"]?\s*$", entry):
        raise ValueError("源码中的 SKILL.md 名称不符")
    if old == current:
        print(f"安装与当前源码一致 {target}")
        return
    if command == "check":
        raise ValueError(f"已安装版本未被改动，但与当前源码不同，可用 update 更新 {target}")

    parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".cwd-stage-", dir=parent.parent) as temp:
        stage = Path(temp) / NAME
        shutil.copytree(src, stage, ignore=lambda _, names: [n for n in names if cache(n)])
        if fingerprint(stage) != current:
            raise ValueError("复制期间源码有变动，已停止安装")
        (stage / MARKER).write_bytes(receipt(target, current))
        if command == "install":
            publish(stage, target)
        else:
            inspect_path(backups)
            backups.mkdir(exist_ok=True)
            if verify(target) != old:
                raise ValueError("安装目录在更新期间发生变化，已停止更新")
            prefix = time.strftime("%Y%m%d-%H%M%S-")
            saved = Path(tempfile.mkdtemp(prefix=prefix, dir=backups)) / NAME
            target.rename(saved)
            try:
                publish(stage, target)
            except BaseException:
                try:
                    if not os.path.lexists(target):
                        saved.rename(target)
                finally:
                    if os.path.lexists(saved):
                        print(f"无法自动还原，旧版保存在 {saved}", file=sys.stderr)
                raise
            print(f"旧版备份 {saved}")
    print(f"安装完成 {target}")


def main():
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", nargs="?", choices=["install", "update", "check"], default="install")
    parser.add_argument("--skills-dir", type=Path, default=home / "skills", help="个人技能父目录")
    args = parser.parse_args()
    try:
        deploy(args.command, args.skills_dir)
    except (OSError, ValueError, RuntimeError) as exc:
        parser.exit(1, f"操作未完成。{exc}\n")


if __name__ == "__main__":
    main()
