#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import importlib
import sys
from pathlib import Path


TOOL_DIR = Path(__file__).resolve().parent
VENDOR_DIR = TOOL_DIR / "_vendor"


def add_vendor_path():
    if not VENDOR_DIR.exists():
        return
    vendor = str(VENDOR_DIR)
    if vendor not in sys.path:
        sys.path.insert(0, vendor)


def import_optional(module_name, install_name=None):
    add_vendor_path()
    try:
        return importlib.import_module(module_name)
    except ImportError as exc:
        package = install_name or module_name
        raise RuntimeError(
            "{} が見つかりません。\n\n"
            "このアプリの依存パッケージが未配置です。\n"
            "build_exe.bat を実行し直すか、以下のコマンドでアプリ内に配置してください:\n"
            '    "%PYTHON_EXE%" -m pip install --target "{}" {}\n\n'
            "現在のPython:\n"
            "{}".format(module_name, VENDOR_DIR, package, sys.executable)
        ) from exc
