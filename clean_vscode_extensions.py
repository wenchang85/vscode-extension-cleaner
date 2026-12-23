#!/usr/bin/env python3
"""Remove older versions from the VS Code extensions directory."""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import stat
import sys
from collections import defaultdict
from dataclasses import dataclass
from functools import cmp_to_key
from pathlib import Path

VERSION_RE = re.compile(
    r"^(?P<core>[0-9]+(?:\.[0-9]+)*)"
    r"(?P<pre>-[0-9A-Za-z.-]+)?"
    r"(?P<build>\+[0-9A-Za-z.-]+)?$"
)


@dataclass(frozen=True)
class ExtensionDir:
    extension_id: str
    version: str
    path: Path


def parse_version(version: str):
    match = VERSION_RE.fullmatch(version)
    if match is None:
        return None

    core = tuple(int(part) for part in match.group("core").split("."))
    prerelease = match.group("pre")

    if prerelease is None:
        prerelease_key = None
    else:
        prerelease_key = tuple(
            (0, int(part)) if part.isdigit() else (1, part)
            for part in prerelease[1:].split(".")
        )

    return core, prerelease_key


def compare_versions(left: str, right: str) -> int:
    left_parsed = parse_version(left)
    right_parsed = parse_version(right)

    if left_parsed is None or right_parsed is None:
        raise ValueError(f"Invalid version: {left!r} or {right!r}")

    left_core, left_pre = left_parsed
    right_core, right_pre = right_parsed

    for index in range(max(len(left_core), len(right_core))):
        left_part = left_core[index] if index < len(left_core) else 0
        right_part = right_core[index] if index < len(right_core) else 0

        if left_part != right_part:
            return -1 if left_part < right_part else 1

    if left_pre is None and right_pre is None:
        return 0
    if left_pre is None:
        return 1
    if right_pre is None:
        return -1
    if left_pre == right_pre:
        return 0

    return -1 if left_pre < right_pre else 1


def read_extension_dir(path: Path) -> ExtensionDir | None:
    manifest_path = path / "package.json"

    if not manifest_path.is_file():
        return None

    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None

    if not isinstance(manifest, dict):
        return None

    publisher = manifest.get("publisher")
    name = manifest.get("name")
    version = manifest.get("version")

    if not all(
        isinstance(value, str) and value.strip()
        for value in (publisher, name, version)
    ):
        return None

    version = version.strip()

    if parse_version(version) is None:
        return None

    return ExtensionDir(
        extension_id=f"{publisher.strip()}.{name.strip()}",
        version=version,
        path=path,
    )


def is_link_like(path: Path) -> bool:
    if path.is_symlink():
        return True

    is_junction = getattr(path, "is_junction", None)
    return bool(is_junction and is_junction())


def collect_cleanup_actions(root: Path):
    groups = defaultdict(list)

    for path in root.iterdir():
        if path.name.startswith(".") or not path.is_dir() or is_link_like(path):
            continue

        extension = read_extension_dir(path)
        if extension is not None:
            groups[extension.extension_id.casefold()].append(extension)

    actions = []

    for extensions in groups.values():
        latest_version = max(
            (extension.version for extension in extensions),
            key=cmp_to_key(compare_versions),
        )

        for extension in extensions:
            if compare_versions(extension.version, latest_version) != 0:
                actions.append((extension, latest_version))

    actions.sort(
        key=lambda item: (
            item[0].extension_id.casefold(),
            item[0].version,
            str(item[0].path).casefold(),
        )
    )

    return actions


def remove_readonly(func, path, _exception):
    os.chmod(path, stat.S_IWRITE)
    func(path)


def delete_extension_dir(path: Path) -> None:
    if sys.version_info >= (3, 12):
        shutil.rmtree(path, onexc=remove_readonly)
    else:
        shutil.rmtree(
            path,
            onerror=lambda func, failed_path, exc_info: remove_readonly(
                func,
                failed_path,
                exc_info[1],
            ),
        )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Clean old VS Code extension versions and keep the newest version."
    )
    parser.add_argument(
        "--extensions-dir",
        type=Path,
        default=Path.home() / ".vscode" / "extensions",
        help="VS Code extensions directory.",
    )
    parser.add_argument(
        "--apply",
        action="store_true",
        help="Delete old versions. Without this flag, only print the plan.",
    )
    args = parser.parse_args()

    root = args.extensions_dir.expanduser().resolve()

    if not root.is_dir():
        print(f"错误：扩展目录不存在：{root}", file=sys.stderr)
        return 2

    actions = collect_cleanup_actions(root)

    if not actions:
        print("没有发现需要清理的历史版本。")
        return 0

    error_count = 0

    for extension, latest_version in actions:
        if not args.apply:
            print(
                f"[预览] 将删除：{extension.path} "
                f"（{extension.version}，保留 {latest_version}）"
            )
            continue

        try:
            delete_extension_dir(extension.path)
        except OSError as exc:
            error_count += 1
            print(
                f"[错误] 删除失败：{extension.path}：{exc}",
                file=sys.stderr,
            )
        else:
            print(
                f"[已删除] {extension.path} "
                f"（{extension.version}，保留 {latest_version}）"
            )

    if not args.apply:
        print("当前仅为预览。确认后加 --apply 执行删除。")
    elif error_count:
        print(
            f"完成，但有 {error_count} 个目录删除失败。",
            file=sys.stderr,
        )
        return 1

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

