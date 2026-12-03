"""File selection and size limit shared by the local CLI tools."""

import os
from pathlib import Path
import stat
import sys


SIZE_LIMIT = 2_000_000_000


def configure_cli_output():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure") and not stream.isatty():
            stream.reconfigure(encoding="utf-8")


def is_link(path):
    info = path.lstat()
    return stat.S_ISLNK(info.st_mode) or bool(
        getattr(info, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT
    )


def regular_files(root):
    if is_link(root):
        raise ValueError(f"路径是链接或重解析点：{root}")
    if root.is_file():
        return [root]
    if not root.is_dir():
        raise ValueError(f"路径不是普通文件或目录：{root}")

    def raise_walk_error(error):
        raise error

    files = []
    for directory, dirs, names in os.walk(root, onerror=raise_walk_error):
        base = Path(directory)
        dirs[:] = [name for name in dirs if not is_link(base / name)]
        files.extend(
            base / name for name in names
            if not is_link(base / name) and (base / name).is_file()
        )
    return sorted(files, key=lambda path: path.relative_to(root).as_posix())
