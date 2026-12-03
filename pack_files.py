"""Group local files by size and optionally archive each group."""

import argparse
from pathlib import Path
import shutil
import sys
import time
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile

from utils.local_files import SIZE_LIMIT, configure_cli_output, regular_files


def fit_in_groups(weights, capacity, count, deadline):
    """Try a fixed group count. Return None only after exhausting the search."""
    remaining = [capacity] * count
    placed = []
    choices = [iter(range(count))]
    seen = [set()]
    while choices:
        if time.monotonic() >= deadline:
            raise TimeoutError
        index = len(placed)
        for group in choices[-1]:
            space = remaining[group]
            if space < weights[index] or space in seen[-1]:
                continue
            seen[-1].add(space)
            remaining[group] -= weights[index]
            placed.append(group)
            if len(placed) == len(weights):
                return placed
            choices.append(iter(range(count)))
            seen.append(set())
            break
        else:
            choices.pop()
            seen.pop()
            if placed:
                group = placed.pop()
                remaining[group] += weights[len(placed)]
    return None


def solve(entries, capacity, seconds=10):
    entries = sorted(entries, key=lambda item: (-item[1], item[0].as_posix()))
    groups = []
    remaining = []
    for path, weight in entries:
        group = next((i for i, space in enumerate(remaining) if space >= weight), None)
        if group is None:
            group = len(groups)
            groups.append([])
            remaining.append(capacity)
        groups[group].append(path)
        remaining[group] -= weight

    weights = [weight for _, weight in entries]
    lower = max(1, (sum(weights) + capacity - 1) // capacity)
    deadline = time.monotonic() + seconds
    while lower < len(groups):
        try:
            assignment = fit_in_groups(weights, capacity, lower, deadline)
        except TimeoutError:
            break
        if assignment is not None:
            groups = [[] for _ in range(lower)]
            for (path, _), group in zip(entries, assignment):
                groups[group].append(path)
            break
        lower += 1
    return groups, lower


def write_zip(target, folder, paths, compression):
    # Clamp timestamps outside the range supported by ZIP.
    with ZipFile(target, "w", compression, strict_timestamps=False) as archive:
        for path in paths:
            archive.write(folder / path, path.as_posix())


def pack(source, output, compress=False, keep_folders=False, limit=SIZE_LIMIT):
    source = source.absolute()
    if not source.is_dir():
        raise ValueError("源路径必须是目录")
    files = regular_files(source)
    output = output.resolve()
    resolved_source = source.resolve()
    if output == resolved_source or resolved_source in output.parents:
        raise ValueError("输出目录必须位于源目录之外")
    if not files:
        raise ValueError("源目录没有可打包的普通文件")

    # Reserve space for the end records, headers, and ZIP64 extra fields.
    capacity = limit - 1 - (98 if compress else 0)
    entries = []
    oversized = []
    for file in files:
        path = file.relative_to(source)
        size = file.stat().st_size
        weight = size
        if compress:
            weight += 128 + 2 * len(path.as_posix().encode("utf-8"))
        if weight > capacity:
            oversized.append(f"{path}（{size} 字节）")
        entries.append((path, weight))
    if oversized:
        raise ValueError("以下文件无法在大小限制内装入单组：\n" + "\n".join(oversized))

    groups, lower = solve(entries, capacity)
    proven = "已证明最少" if lower == len(groups) else "限时内未证明最少"
    print(f"分组数 {len(groups)}，下界 {lower}，{proven}")
    output.mkdir()
    folders = []
    archives = []
    try:
        for index, paths in enumerate(groups, start=1):
            folder = output / f"part-{index:03d}"
            folders.append(folder)
            size = 0
            for path in paths:
                destination = folder / path
                destination.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source / path, destination)
                size += destination.stat().st_size
            if size >= limit:
                raise ValueError(f"复制后的分组达到大小上限：{folder}")
            if compress:
                target = folder.with_suffix(".zip.partial")
                archives.append(target)
                write_zip(target, folder, paths, ZIP_DEFLATED)
                if target.stat().st_size >= limit:
                    write_zip(target, folder, paths, ZIP_STORED)
                if target.stat().st_size >= limit:
                    raise ValueError(f"ZIP 达到大小上限：{target}")
                with ZipFile(target) as archive:
                    if archive.namelist() != [path.as_posix() for path in paths]:
                        raise ValueError(f"ZIP 成员校验失败：{target}")
                    if archive.testzip() is not None:
                        raise ValueError(f"ZIP CRC 校验失败：{target}")
        for target in archives:
            target.rename(target.with_suffix(""))
    finally:
        for target in archives:
            target.unlink(missing_ok=True)

    if compress and not keep_folders:
        for folder, paths in zip(folders, groups):
            # Remove only copies and directories created for this group.
            directories = {folder}
            for path in paths:
                file = folder / path
                file.unlink()
                directories.update(parent for parent in file.parents if folder in parent.parents)
            for directory in sorted(directories, key=lambda p: len(p.parts), reverse=True):
                directory.rmdir()


def main():
    parser = argparse.ArgumentParser(description="按大小分组并可选生成 ZIP")
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--compress", action="store_true")
    parser.add_argument("--keep-folders", action="store_true")
    args = parser.parse_args()
    if args.keep_folders and not args.compress:
        parser.error("--keep-folders 需要 --compress")
    try:
        pack(args.source.absolute(), args.output, args.compress, args.keep_folders)
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    configure_cli_output()
    raise SystemExit(main())
