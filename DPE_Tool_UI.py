#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import subprocess
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk


APP_NAME = "INUNU One Editor"
APP_DIR = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
TOOLS_DIR = APP_DIR / "_tools"
RUN_BAT = TOOLS_DIR / "DPE_UI_Run.bat"
ICON_PATH = TOOLS_DIR / "Inunuwan.ico"
TARGET_FILE = APP_DIR / "dpe_target_path.txt"


class LauncherApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title(APP_NAME)
        self.geometry("700x710")
        self.resizable(False, False)
        if ICON_PATH.exists():
            try:
                self.iconbitmap(str(ICON_PATH))
            except Exception:
                pass
        self.target_var = tk.StringVar(value=self.load_target_path())
        self._create_widgets()

    def _create_widgets(self):
        style = ttk.Style(self)
        try:
            style.theme_use("vista")
        except Exception:
            pass

        root = ttk.Frame(self, padding=20)
        root.pack(fill="both", expand=True)

        ttk.Label(root, text=APP_NAME, font=("", 18, "bold")).pack(anchor="w")

        ttk.Label(root, text="アプリ配置フォルダ", foreground="#5b626b").pack(anchor="w", pady=(10, 4))
        app_box = tk.Text(
            root,
            height=2,
            wrap="word",
            relief="solid",
            borderwidth=1,
            background="#ffffff",
            foreground="#202124",
        )
        app_box.insert("1.0", str(APP_DIR))
        app_box.config(state="disabled")
        app_box.pack(fill="x", pady=(0, 12))

        ttk.Label(root, text="編集対象のDPEフォルダ", foreground="#5b626b").pack(anchor="w", pady=(0, 4))
        target_row = ttk.Frame(root)
        target_row.pack(fill="x", pady=(0, 6))
        ttk.Entry(target_row, textvariable=self.target_var).pack(side="left", fill="x", expand=True)
        ttk.Button(target_row, text="参照", command=self.browse_target).pack(side="left", padx=(8, 0))
        ttk.Button(target_row, text="開く", command=self.open_target).pack(side="left", padx=(8, 0))

        ttk.Label(
            root,
            text="`BPRJ0.gba`、`include`、`src`、`strings`、`scripts` を含む DPE ルートを指定してください。",
            foreground="#5b626b",
            justify="left",
        ).pack(anchor="w", pady=(0, 16))

        grid = ttk.Frame(root)
        grid.pack(fill="x")
        grid.columnconfigure(0, weight=1)
        grid.columnconfigure(1, weight=1)

        self._button(grid, "DPEをビルドして test.gba を作成", "build", 0, 0, colspan=2, primary=True)
        self._button(grid, "環境確認", "check", 1, 0)
        self._button(grid, "DPEフォルダを開く", "folder", 1, 1)
        self._button(grid, "data_extractor.py を実行", "extract", 2, 0)
        self._button(grid, "Python 3.7 コマンドプロンプト", "shell", 3, 0, colspan=2)

        ttk.Separator(root, orient="horizontal").pack(fill="x", pady=18)

        tool_grid = ttk.Frame(root)
        tool_grid.pack(fill="x")
        tool_grid.columnconfigure(0, weight=1)
        tool_grid.columnconfigure(1, weight=1)

        self._button(tool_grid, "レコード単体編集", "species", 0, 0)
        self._button(tool_grid, "特性・道具 日本語名管理", "tsv_editor", 0, 1)
        self._button(tool_grid, "データリストをインポート", "bulk_edit", 1, 0)
        self._button(tool_grid, "データリストのエクスポート", "csv_export", 1, 1)

        note = (
            "アプリ本体は DPE の外に置けます。\n"
            "実行時は選択した DPE フォルダを対象にし、Python は DPE_PYTHON、"
            "このフォルダ内の python37、インストール済みPython の順に検出します。"
        )
        ttk.Label(root, text=note, foreground="#5b626b", justify="left").pack(anchor="w", pady=(14, 0))

    def _button(self, parent, text, action, row, column, colspan=1, primary=False):
        button = tk.Button(
            parent,
            text=text,
            command=lambda a=action: self.run_action(a),
            anchor="w",
            relief="solid",
            borderwidth=1,
            padx=12,
            pady=10,
            background="#1f6feb" if primary else "#ffffff",
            foreground="#ffffff" if primary else "#1f2328",
            activebackground="#185abd" if primary else "#eef4ff",
            activeforeground="#ffffff" if primary else "#1f2328",
            font=("", 10, "bold" if primary else "normal"),
        )
        button.grid(row=row, column=column, columnspan=colspan, sticky="ew", padx=5, pady=5, ipady=4)

    def load_target_path(self):
        if TARGET_FILE.exists():
            try:
                return TARGET_FILE.read_text(encoding="utf-8").strip()
            except Exception:
                return ""
        return ""

    def save_target_path(self, path):
        try:
            TARGET_FILE.write_text(path.strip() + "\n", encoding="utf-8")
        except Exception as exc:
            messagebox.showerror("保存エラー", str(exc))
            return False
        return True

    def browse_target(self):
        current = self.target_var.get().strip()
        initial = current if Path(current).exists() else str(Path.home())
        path = filedialog.askdirectory(title="編集対象のDPEフォルダを選択", initialdir=initial)
        if not path:
            return
        self.target_var.set(path)
        self.save_target_path(path)

    def open_target(self):
        target = self.target_var.get().strip()
        if not target:
            messagebox.showerror("対象未設定", "編集対象のDPEフォルダを指定してください。")
            return
        path = Path(target)
        if not path.exists():
            messagebox.showerror("対象エラー", "指定フォルダが見つかりません。")
            return
        subprocess.Popen(["explorer", str(path)])

    def validate_target(self):
        target = self.target_var.get().strip()
        if not target:
            messagebox.showerror("対象未設定", "編集対象のDPEフォルダを指定してください。")
            return None

        path = Path(target).resolve()
        required = [
            path / "include",
            path / "src",
            path / "strings",
            path / "scripts",
            path / "include" / "species.h",
        ]
        missing = [str(p) for p in required if not p.exists()]
        if missing:
            messagebox.showerror(
                "対象エラー",
                "DPEルートとして必要なファイル/フォルダが不足しています。\n\n" + "\n".join(missing),
            )
            return None

        self.target_var.set(str(path))
        self.save_target_path(str(path))
        return path

    def run_action(self, action):
        if not RUN_BAT.exists():
            messagebox.showerror("起動エラー", "_tools\\DPE_UI_Run.bat が見つかりません。")
            return

        target = self.validate_target()
        if target is None:
            return

        env = os.environ.copy()
        env["DPE_PROJECT_ROOT"] = str(target)
        for name in ("TCL_LIBRARY", "TK_LIBRARY", "TCLLIBPATH", "TCL_LIBRARY_PATH", "TK_LIBRARY_PATH"):
            env.pop(name, None)

        try:
            subprocess.Popen(
                ["cmd.exe", "/c", str(RUN_BAT), action],
                cwd=str(APP_DIR),
                env=env,
            )
        except Exception as exc:
            messagebox.showerror("起動エラー", str(exc))


if __name__ == "__main__":
    LauncherApp().mainloop()
