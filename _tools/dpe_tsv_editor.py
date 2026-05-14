#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 作成者: C2H4
# 特性・道具の日本語名 TSV ファイルを編集し、PokeAPI から自動取得するツール

import json
import os
import re
import sys
import threading
import time
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path
from urllib.request import urlopen, Request
from urllib.error import URLError

from dpe_dependencies import add_vendor_path

add_vendor_path()

_UA = "DPE-Tool/1.0 (PokeAPI client)"

# requests が利用可能な場合は Session を優先する（Cloudflare 対策）
try:
    import requests as _req
    _session = _req.Session()
    _session.headers.update({"User-Agent": _UA})
    _HAS_REQUESTS = True
except ImportError:
    _HAS_REQUESTS = False

TOOL_DIR = Path(__file__).resolve().parent
APP_DIR  = TOOL_DIR.parent if TOOL_DIR.name == "_tools" else TOOL_DIR
ROOT     = Path(os.environ.get("DPE_PROJECT_ROOT", APP_DIR.parent)).resolve()
POKEAPI  = "https://pokeapi.co/api/v2"
APP_ICON = TOOL_DIR / "Inunuwan.ico"


#-------------------------------------------------------------------------------
# TSV ファイルを読み込む処理（コメント行を除外）
#-------------------------------------------------------------------------------
def load_tsv(path):
    labels = {}
    p = Path(path)
    if not p.exists():
        return labels
    for line in p.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        parts = line.split("\t", 1)
        if len(parts) == 2:
            labels[parts[0].strip()] = parts[1].strip()
    return labels


#-------------------------------------------------------------------------------
# TSV ファイルへ書き込む処理（ヘッダーコメント付き）
#-------------------------------------------------------------------------------
def save_tsv(path, labels, header_comment):
    lines = [header_comment, ""]
    for key in sorted(labels):
        lines.append("{}\t{}".format(key, labels[key]))
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


#-------------------------------------------------------------------------------
# include/*.h ファイルからプレフィックス付き定数名を全て取得する処理
#-------------------------------------------------------------------------------
def load_constants_from_h(h_path, prefix):
    if not Path(h_path).exists():
        return []
    text = Path(h_path).read_text(encoding="utf-8")
    return re.findall(r"^#define\s+{prefix}([A-Z0-9_]+)\s+".format(prefix=prefix), text, re.M)


#-------------------------------------------------------------------------------
# URL から JSON を取得する処理（requests 優先 / urllib フォールバック）
#-------------------------------------------------------------------------------
def fetch_json(url, retry=3):
    for attempt in range(retry):
        try:
            if _HAS_REQUESTS:
                resp = _session.get(url, timeout=12)
                resp.raise_for_status()
                return resp.json()
            else:
                req = Request(url, headers={"User-Agent": _UA})
                with urlopen(req, timeout=12) as resp:
                    return json.loads(resp.read().decode("utf-8"))
        except Exception as exc:
            if attempt < retry - 1:
                time.sleep(1.5)
            else:
                raise RuntimeError(str(exc))


#-------------------------------------------------------------------------------
# JSON レスポンスから日本語名を取得する処理
#-------------------------------------------------------------------------------
def get_jp_name(data):
    for entry in data.get("names", []):
        if entry.get("language", {}).get("name", "") in ("ja", "ja-Hrkt"):
            return entry.get("name", "")
    return ""


#-------------------------------------------------------------------------------
# DPE 定数名を PokeAPI 名形式に変換する処理（MASTER_BALL → master-ball）
#-------------------------------------------------------------------------------
def dpe_to_api(name):
    return name.lower().replace("_", "-")


#-------------------------------------------------------------------------------
# TSV 編集タブ（特性・道具どちらにも使用）
#-------------------------------------------------------------------------------
class TsvTab(ttk.Frame):
    def __init__(self, parent, tsv_path, h_path, h_prefix, api_endpoint, label_name):
        super().__init__(parent, padding=8)
        self.tsv_path    = Path(tsv_path)
        self.h_path      = h_path
        self.h_prefix    = h_prefix
        self.api_endpoint = api_endpoint
        self.label_name  = label_name
        self.labels      = {}
        self.all_keys    = []
        self._stop_flag  = False
        self._create_widgets()
        self._reload()

    #-------------------------------------------------------------------------------
    # タブ内のウィジェットを構築する処理
    #-------------------------------------------------------------------------------
    def _create_widgets(self):
        # 検索バー
        top = ttk.Frame(self)
        top.pack(fill="x", pady=(0, 4))
        ttk.Label(top, text="検索:").pack(side="left")
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._refresh_tree())
        ttk.Entry(top, textvariable=self.search_var, width=24).pack(side="left", padx=4)
        ttk.Label(top, text="表示:").pack(side="left", padx=(12, 0))
        self.filter_var = tk.StringVar(value="すべて")
        ttk.Combobox(top, textvariable=self.filter_var,
                     values=["すべて", "設定済み", "未設定"],
                     width=10, state="readonly").pack(side="left", padx=4)
        self.filter_var.trace_add("write", lambda *_: self._refresh_tree())

        # ツリービュー（テーブル）
        mid = ttk.Frame(self)
        mid.pack(fill="both", expand=True)
        cols = ("en", "jp")
        self.tree = ttk.Treeview(mid, columns=cols, show="headings", height=14)
        self.tree.heading("en", text="英語定数")
        self.tree.heading("jp", text="日本語名")
        self.tree.column("en", width=220, stretch=False)
        self.tree.column("jp", width=240)
        vsb = ttk.Scrollbar(mid, command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.pack(side="left", fill="both", expand=True)
        vsb.pack(side="right", fill="y")
        self.tree.bind("<<TreeviewSelect>>", self._on_select)

        # 編集フォーム
        form = ttk.LabelFrame(self, text="編集", padding=6)
        form.pack(fill="x", pady=(6, 0))

        ttk.Label(form, text="英語定数:").grid(row=0, column=0, sticky="w", padx=4)
        self.en_var = tk.StringVar()
        ttk.Entry(form, textvariable=self.en_var, width=30, state="readonly").grid(
            row=0, column=1, sticky="we", padx=4)

        ttk.Label(form, text="日本語名:").grid(row=1, column=0, sticky="w", padx=4, pady=4)
        self.jp_var = tk.StringVar()
        jp_entry = ttk.Entry(form, textvariable=self.jp_var, width=30)
        jp_entry.grid(row=1, column=1, sticky="we", padx=4, pady=4)
        jp_entry.bind("<Return>", lambda _: self._apply_edit())

        btn_row = ttk.Frame(form)
        btn_row.grid(row=2, column=0, columnspan=2, sticky="w", padx=4, pady=(0, 2))
        ttk.Button(btn_row, text="適用", command=self._apply_edit).pack(side="left", padx=2)
        ttk.Button(btn_row, text="削除", command=self._delete_entry).pack(side="left", padx=2)
        form.columnconfigure(1, weight=1)

        # PokeAPI 取得 / 保存
        bot = ttk.Frame(self)
        bot.pack(fill="x", pady=(8, 0))

        self.fetch_btn = ttk.Button(bot, text="PokeAPI から未設定分を自動取得",
                                    command=self._start_fetch)
        self.fetch_btn.pack(side="left", padx=(0, 6))

        self.stop_btn = ttk.Button(bot, text="中止", command=self._stop_fetch,
                                   state="disabled")
        self.stop_btn.pack(side="left")

        ttk.Button(bot, text="ファイルに保存", command=self._save).pack(side="right")

        # プログレスバー + ステータス
        prog_row = ttk.Frame(self)
        prog_row.pack(fill="x", pady=(4, 0))
        self.progress = ttk.Progressbar(prog_row, mode="determinate")
        self.progress.pack(fill="x", side="top")
        self.status_var = tk.StringVar()
        ttk.Label(prog_row, textvariable=self.status_var, foreground="#5b626b").pack(
            anchor="w", pady=(2, 0))

    #-------------------------------------------------------------------------------
    # TSV と .h ファイルを再読み込みしてツリーを更新する処理
    #-------------------------------------------------------------------------------
    def _reload(self):
        self.labels = load_tsv(self.tsv_path)
        raw_keys    = load_constants_from_h(self.h_path, self.h_prefix)
        # .h に同じ定数が複数回定義されていても重複を除去して順序を保持する
        seen = set()
        self.all_keys = []
        for k in raw_keys:
            if k not in seen:
                seen.add(k)
                self.all_keys.append(k)
        # .h に無いカスタムエントリも保持する
        for k in self.labels:
            if k not in seen:
                seen.add(k)
                self.all_keys.append(k)
        self._refresh_tree()
        self.status_var.set("{} 件登録済み / {} 件定数".format(
            len(self.labels), len(self.all_keys)))

    #-------------------------------------------------------------------------------
    # 検索・フィルターに合わせてツリーを再描画する処理
    #-------------------------------------------------------------------------------
    def _refresh_tree(self):
        self.tree.delete(*self.tree.get_children())
        search  = self.search_var.get().lower()
        flt     = self.filter_var.get()

        for key in self.all_keys:
            jp = self.labels.get(key, "")
            if flt == "設定済み" and not jp:
                continue
            if flt == "未設定" and jp:
                continue
            if search and search not in key.lower() and search not in jp.lower():
                continue
            tag = "set" if jp else "unset"
            self.tree.insert("", "end", iid=key, values=(key, jp or "(未設定)"), tags=(tag,))

        self.tree.tag_configure("unset", foreground="#aaaaaa")

    def _on_select(self, _event=None):
        sel = self.tree.selection()
        if not sel:
            return
        key = sel[0]
        self.en_var.set(key)
        self.jp_var.set(self.labels.get(key, ""))

    #-------------------------------------------------------------------------------
    # 選択中の行に編集内容を適用する処理
    #-------------------------------------------------------------------------------
    def _apply_edit(self):
        key = self.en_var.get().strip()
        jp  = self.jp_var.get().strip()
        if not key:
            return
        if jp:
            self.labels[key] = jp
            if key not in self.all_keys:
                self.all_keys.append(key)
        else:
            self.labels.pop(key, None)
        self._refresh_tree()
        self.status_var.set("{} 件登録済み".format(len(self.labels)))
        # 同じ行を再選択する
        try:
            self.tree.selection_set(key)
            self.tree.see(key)
        except Exception:
            pass

    #-------------------------------------------------------------------------------
    # 選択中の行を削除する処理
    #-------------------------------------------------------------------------------
    def _delete_entry(self):
        key = self.en_var.get().strip()
        if not key:
            return
        self.labels.pop(key, None)
        self.en_var.set("")
        self.jp_var.set("")
        self._refresh_tree()
        self.status_var.set("{} 件登録済み".format(len(self.labels)))

    #-------------------------------------------------------------------------------
    # TSV ファイルに現在の内容を保存する処理
    #-------------------------------------------------------------------------------
    def _save(self):
        comment = (
            "# {} 日本語名変換テーブル\n"
            "# 形式: 英語定数<TAB>日本語名\n"
            "# NeoDark 固有エントリは手動で追記してください"
        ).format(self.label_name)
        save_tsv(self.tsv_path, self.labels, comment)
        messagebox.showinfo("保存完了",
                            "{}件のエントリを保存しました。\n{}".format(
                                len(self.labels), self.tsv_path))

    #-------------------------------------------------------------------------------
    # PokeAPI 取得スレッドを開始する処理
    #-------------------------------------------------------------------------------
    def _start_fetch(self):
        missing = [k for k in self.all_keys if k not in self.labels]
        if not missing:
            messagebox.showinfo("情報", "未設定のエントリはありません。")
            return
        self._stop_flag = False
        self.fetch_btn.config(state="disabled")
        self.stop_btn.config(state="normal")
        self.progress["maximum"] = len(missing)
        self.progress["value"]   = 0
        t = threading.Thread(target=self._fetch_worker, args=(missing,), daemon=True)
        t.start()

    def _stop_fetch(self):
        self._stop_flag = True
        self.stop_btn.config(state="disabled")

    #-------------------------------------------------------------------------------
    # PokeAPI から日本語名を取得するバックグラウンド処理
    #-------------------------------------------------------------------------------
    def _fetch_worker(self, missing):
        # PokeAPI のエンドポイント一覧を取得してキャッシュする
        try:
            list_data = fetch_json("{}/{}/?limit=9999".format(POKEAPI, self.api_endpoint))
            api_map   = {e["name"]: e["url"] for e in list_data.get("results", [])}
        except RuntimeError as exc:
            self._after(lambda: messagebox.showerror(
                "エラー", "PokeAPI への接続に失敗しました:\n{}".format(exc)))
            self._after(self._fetch_done)
            return

        matched = 0
        for i, key in enumerate(missing):
            if self._stop_flag:
                break

            api_name = dpe_to_api(key)
            url = api_map.get(api_name)

            # ハイフンなし形式でも試みる（例: LIGHTNINGROD → lightningrod）
            if not url:
                alt = api_name.replace("-", "")
                url = next((v for k, v in api_map.items()
                            if k.replace("-", "") == alt), None)

            if url:
                try:
                    jp = get_jp_name(fetch_json(url))
                    if jp:
                        self.labels[key] = jp
                        matched += 1
                except RuntimeError:
                    pass
                time.sleep(0.2)

            prog = i + 1
            self._after(lambda p=prog, k=key, m=matched: self._fetch_progress(p, k, m))

        self._after(self._fetch_done)

    def _fetch_progress(self, prog, key, matched):
        self.progress["value"] = prog
        total = int(self.progress["maximum"])
        self.status_var.set("取得中... {}/{} 件完了（日本語名あり: {} 件）".format(
            prog, total, matched))
        self._refresh_tree()

    def _fetch_done(self):
        self.fetch_btn.config(state="normal")
        self.stop_btn.config(state="disabled")
        self._refresh_tree()
        self.status_var.set("{} 件登録済み（保存するには「ファイルに保存」を押してください）".format(
            len(self.labels)))

    def _after(self, fn):
        try:
            self.after(0, fn)
        except Exception:
            pass


#-------------------------------------------------------------------------------
# TSV エディタアプリ本体
#-------------------------------------------------------------------------------
class TsvEditorApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("INUNU One Editor - 特性・道具 日本語名管理")
        self.geometry("720x640")
        self.resizable(True, True)
        if APP_ICON.exists():
            try:
                self.iconbitmap(str(APP_ICON))
            except Exception:
                pass
        self._create_widgets()

    #-------------------------------------------------------------------------------
    # タブコントロールを構築する処理
    #-------------------------------------------------------------------------------
    def _create_widgets(self):
        nb = ttk.Notebook(self)
        nb.pack(fill="both", expand=True, padx=8, pady=8)

        ability_tab = TsvTab(
            nb,
            tsv_path     = TOOL_DIR / "ability_names_ja.tsv",
            h_path       = ROOT / "include" / "abilities.h",
            h_prefix     = "ABILITY_",
            api_endpoint = "ability",
            label_name   = "特性",
        )
        item_tab = TsvTab(
            nb,
            tsv_path     = TOOL_DIR / "item_names_ja.tsv",
            h_path       = ROOT / "include" / "items.h",
            h_prefix     = "ITEM_",
            api_endpoint = "item",
            label_name   = "道具",
        )

        nb.add(ability_tab, text="  特性 (abilities)  ")
        nb.add(item_tab,    text="  道具 (items)  ")


if __name__ == "__main__":
    TsvEditorApp().mainloop()
