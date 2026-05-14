#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 作成者: C2H4

import csv
import os
import re
import subprocess
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path

TOOL_DIR = Path(__file__).resolve().parent
APP_DIR = TOOL_DIR.parent if TOOL_DIR.name == "_tools" else TOOL_DIR
ROOT = Path(os.environ.get("DPE_PROJECT_ROOT", APP_DIR.parent)).resolve()

sys.path.insert(0, str(TOOL_DIR))
from dpe_dependencies import import_optional
from dpe_species_tool import (
    DISPLAY_LABELS, ABILITY_LABELS, ITEM_LABELS, find_constants,
    JP_LABEL_MAP, to_japanese,
)
APP_ICON = TOOL_DIR / "Inunuwan.ico"

# (フィールドキー, 表示名, 対応hファイルグループ)
ALL_FIELDS = [
    ("macro",         "SPECIES_名",         "species.h"),
    ("dex_no",        "全国図鑑番号",       "pokedex.h"),
    ("sprite_no",     "画像番号",           "sprite_data.h"),
    ("sprite_name",   "画像名サフィックス", "sprite_data.h"),
    ("hp",            "HP",                 "base_stats.h"),
    ("attack",        "攻撃",               "base_stats.h"),
    ("defense",       "防御",               "base_stats.h"),
    ("sp_attack",     "特攻",               "base_stats.h"),
    ("sp_defense",    "特防",               "base_stats.h"),
    ("speed",         "素早さ",             "base_stats.h"),
    ("type1",         "タイプ1",            "types.h"),
    ("type2",         "タイプ2",            "types.h"),
    ("catch_rate",    "捕獲率",             "base_stats.h"),
    ("exp_yield",     "経験値",             "base_stats.h"),
    ("ev_hp",         "努力値HP",           "base_stats.h"),
    ("ev_attack",     "努力値攻撃",         "base_stats.h"),
    ("ev_defense",    "努力値防御",         "base_stats.h"),
    ("ev_sp_attack",  "努力値特攻",         "base_stats.h"),
    ("ev_sp_defense", "努力値特防",         "base_stats.h"),
    ("ev_speed",      "努力値素早さ",       "base_stats.h"),
    ("item1",         "道具1",              "items.h"),
    ("item2",         "道具2",              "items.h"),
    ("gender_ratio",  "性別",               "base_stats.h"),
    ("egg_cycles",    "孵化歩数",           "base_stats.h"),
    ("friendship",    "なつき",             "base_stats.h"),
    ("growth_rate",   "成長",               "base_stats.h"),
    ("egg_group1",    "タマゴ1",            "base_stats.h"),
    ("egg_group2",    "タマゴ2",            "base_stats.h"),
    ("ability1",      "特性1",              "abilities.h"),
    ("ability2",      "特性2",              "abilities.h"),
    ("hidden_ability","隠れ特性",           "abilities.h"),
    ("safari_flee",   "サファリ",           "base_stats.h"),
    ("no_flip",       "noFlip",             "base_stats.h"),
    ("height",        "高さ",               "pokedex.h"),
    ("weight",        "重さ",               "pokedex.h"),
    ("category",      "分類",               "pokedex.h"),
    ("dex_text",      "図鑑説明文",         "strings"),
]

H_FILE_GROUPS = ["(すべて)"] + sorted(set(f[2] for f in ALL_FIELDS))

BASE_STATS_FIELD_MAP = {
    "baseHP": "hp", "baseAttack": "attack", "baseDefense": "defense",
    "baseSpAttack": "sp_attack", "baseSpDefense": "sp_defense", "baseSpeed": "speed",
    "type1": "type1", "type2": "type2", "catchRate": "catch_rate",
    "expYield": "exp_yield", "evYield_HP": "ev_hp", "evYield_Attack": "ev_attack",
    "evYield_Defense": "ev_defense", "evYield_SpAttack": "ev_sp_attack",
    "evYield_SpDefense": "ev_sp_defense", "evYield_Speed": "ev_speed",
    "item1": "item1", "item2": "item2", "genderRatio": "gender_ratio",
    "eggCycles": "egg_cycles", "friendship": "friendship",
    "growthRate": "growth_rate", "eggGroup1": "egg_group1", "eggGroup2": "egg_group2",
    "ability1": "ability1", "ability2": "ability2",
    "safariZoneFleeRate": "safari_flee", "hiddenAbility": "hidden_ability",
    "noFlip": "no_flip",
}

COMBO_PREFIXES = {
    "type1": "TYPE_", "type2": "TYPE_",
    "item1": "ITEM_", "item2": "ITEM_",
    "growth_rate": "GROWTH_",
    "egg_group1": "EGG_GROUP_", "egg_group2": "EGG_GROUP_",
    "ability1": "ABILITY_", "ability2": "ABILITY_",
    "hidden_ability": "ABILITY_",
}

# 各ヘッダーの日本語説明（Excelのコメントに使用）
FIELD_DESCRIPTIONS = {
    "species_code":   "ポケモンの内部ID番号（16進数も可、例: 0x5A7）",
    "jp_name":        "ゲーム内の表示名（日本語）",
    "macro":          "SPECIES_XXX の XXX 部分（英大文字・数字・アンダースコア）",
    "dex_no":         "全国図鑑番号",
    "sprite_no":      "画像ファイルの番号（例: 001, 1402）",
    "sprite_name":    "画像ファイル名のサフィックス（例: Bulbasaur）",
    "hp":             "HP種族値",
    "attack":         "攻撃種族値",
    "defense":        "防御種族値",
    "sp_attack":      "特攻種族値",
    "sp_defense":     "特防種族値",
    "speed":          "素早さ種族値",
    "type1":          "タイプ1（必須）",
    "type2":          "タイプ2（単タイプの場合はtype1と同じ値）",
    "catch_rate":     "捕獲率（0〜255）",
    "exp_yield":      "倒したときの獲得経験値基礎値",
    "ev_hp":          "HP努力値（倒したときに付与、0〜3）",
    "ev_attack":      "攻撃努力値（0〜3）",
    "ev_defense":     "防御努力値（0〜3）",
    "ev_sp_attack":   "特攻努力値（0〜3）",
    "ev_sp_defense":  "特防努力値（0〜3）",
    "ev_speed":       "素早さ努力値（0〜3）",
    "item1":          "野生が持つアイテム1（item_names_ja.tsv で日本語対応可）",
    "item2":          "野生が持つアイテム2（item_names_ja.tsv で日本語対応可）",
    "gender_ratio":   "オス・メスの比率",
    "egg_cycles":     "孵化ステップ（実歩数 = egg_cycles × 256 + 256）",
    "friendship":     "初期なつき度（0〜255）",
    "growth_rate":    "経験値曲線（成長速度）",
    "egg_group1":     "タマゴグループ1",
    "egg_group2":     "タマゴグループ2",
    "ability1":       "通常特性1",
    "ability2":       "通常特性2（なし = NONE）",
    "hidden_ability": "隠れ特性",
    "safari_flee":    "サファリゾーン逃走率（0〜255）",
    "no_flip":        "反転しない = TRUE / 反転する = FALSE",
    "height":         "高さ（0.1m単位、例: 7 → 0.7m）",
    "weight":         "重さ（0.1kg単位、例: 69 → 6.9kg）",
    "category":       "図鑑分類（括弧なしで入力。保存時に自動付与）",
    "dex_text":       "図鑑説明文（\\n で改行）",
}

# Excel プルダウン対象フィールド
EXCEL_DROPDOWN_FIELDS = {
    "type1", "type2",
    "item1", "item2",
    "gender_ratio", "growth_rate",
    "egg_group1", "egg_group2",
    "ability1", "ability2", "hidden_ability",
    "no_flip",
}


#-------------------------------------------------------------------------------
# DPEフォルダ内のテキストファイルを読み込む処理
#-------------------------------------------------------------------------------
def read_text(rel_path):
    return (ROOT / rel_path).read_text(encoding="utf-8")


#-------------------------------------------------------------------------------
# 末尾の空行と//コメント行を除去する処理（Special Form Entries 対策）
#-------------------------------------------------------------------------------
def _strip_tail_comments(text):
    if not text:
        return text
    lines = text.split('\n')
    while lines and (not lines[-1].strip() or lines[-1].lstrip().startswith('//')):
        lines.pop()
    return '\n'.join(lines).strip()


# to_japanese は dpe_species_tool からインポート済み


#-------------------------------------------------------------------------------
# DPEフォルダ内のすべてのファイルを一度だけ読み込んで保持するクラス
#-------------------------------------------------------------------------------
class BulkLoader:
    def __init__(self):
        self.species_h        = read_text("include/species.h")
        self.pokedex_h        = read_text("include/pokedex.h")
        self.front_pic_table  = read_text("src/Front_Pic_Table.c")
        self.base_stats_c     = read_text("src/Base_Stats.c")
        self.pokedex_data_tbl = read_text("src/Pokedex_Data_Table.c")
        self.name_string      = read_text("strings/Pokemon_Name_Table.string")
        self.dex_string       = read_text("strings/Pokedex_Data.string")

    #-------------------------------------------------------------------------------
    # species.hからすべてのスペシーズ (macro, code) リストを取得する処理
    #-------------------------------------------------------------------------------
    def get_all_species(self):
        defs = re.findall(
            r"^#define\s+SPECIES_([A-Z0-9_]+)\s+(0x[0-9A-Fa-f]+|\d+)\s*$",
            self.species_h, re.M
        )
        seen = set()
        result = []
        for name, value in defs:
            if not name:
                continue
            code = int(value, 0)
            if code not in seen:
                seen.add(code)
                result.append({"macro": name, "species_code": code})
        result.sort(key=lambda x: x["species_code"])
        return result

    #-------------------------------------------------------------------------------
    # 指定のmacroとcodeからスペシーズの全フィールドデータを取得する処理
    #-------------------------------------------------------------------------------
    def load(self, macro, code):
        data = {"macro": macro, "species_code": code}

        m = re.search(
            r"^#define\s+NATIONAL_DEX_{}\s+(\d+)\s*$".format(re.escape(macro)),
            self.pokedex_h, re.M
        )
        data["dex_no"] = m.group(1) if m else ""

        m = re.search(
            r"^#org @NAME_{}\s*\n(.*?)(?=^#org @|\Z)".format(re.escape(macro)),
            self.name_string, re.M | re.S
        )
        data["jp_name"] = _strip_tail_comments(m.group(1).strip()) if m else ""

        m = re.search(
            r"\[SPECIES_{}\]\s*=\s*\{{gFrontSprite(\d+)([A-Za-z0-9_]+)Tiles".format(re.escape(macro)),
            self.front_pic_table
        )
        data["sprite_no"]   = m.group(1) if m else ""
        data["sprite_name"] = m.group(2) if m else ""

        m = re.search(
            r"\[SPECIES_{}\]\s*=\s*\{{(.*?)\n\t\}},".format(re.escape(macro)),
            self.base_stats_c, re.S
        )
        if m:
            block = m.group(1)
            for c_name, key in BASE_STATS_FIELD_MAP.items():
                fm = re.search(r"\.{}\s*=\s*([^,\n]+)".format(c_name), block)
                if not fm:
                    continue
                val = fm.group(1).strip()
                prefix = COMBO_PREFIXES.get(key)
                if prefix and val.startswith(prefix):
                    val = val[len(prefix):]
                data[key] = val

        if data.get("dex_no"):
            m = re.search(
                r"\[NATIONAL_DEX_{}\]\s*=\s*\{{(.*?)\n\t\}},".format(re.escape(macro)),
                self.pokedex_data_tbl, re.S
            )
            if m:
                block = m.group(1)
                cat_m = re.search(r"\.categoryName\s*=\s*(\{[^}]*\})", block)
                if cat_m:
                    cat = cat_m.group(1).strip()
                    if cat.startswith("{") and cat.endswith("}"):
                        cat = cat[1:-1]
                    data["category"] = cat
                for c_name, key in [("height", "height"), ("weight", "weight")]:
                    fm = re.search(r"\.{}\s*=\s*([^,\n]+)".format(c_name), block)
                    if fm:
                        data[key] = fm.group(1).strip()

        m = re.search(
            r"^#org @DEX_ENTRY_{}\s*\n(.*?)(?=^#org @|\Z)".format(re.escape(macro)),
            self.dex_string, re.M | re.S
        )
        data["dex_text"] = _strip_tail_comments(m.group(1).strip()) if m else ""

        return data


#-------------------------------------------------------------------------------
# 選択されたフィールドで全スペシーズをCSV出力する処理
#-------------------------------------------------------------------------------
def export_csv(output_path, selected_keys):
    loader = BulkLoader()
    all_species = loader.get_all_species()

    headers = ["species_code", "jp_name"] + [k for k in selected_keys if k not in ("species_code", "jp_name")]
    count = 0
    errors = 0

    with open(output_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(headers)
        for entry in all_species:
            try:
                data = loader.load(entry["macro"], entry["species_code"])
                row = [to_japanese(k, data.get(k, "")) for k in headers]
                writer.writerow(row)
                count += 1
            except Exception:
                errors += 1

    return count, errors


#-------------------------------------------------------------------------------
# 選択されたフィールドで全スペシーズをExcel出力する処理（プルダウン・注釈付き）
#-------------------------------------------------------------------------------
def export_excel(output_path, selected_keys):
    openpyxl = import_optional("openpyxl")
    from openpyxl.comments import Comment
    from openpyxl.worksheet.datavalidation import DataValidation
    from openpyxl.styles import Font, PatternFill
    from openpyxl.utils import get_column_letter

    loader = BulkLoader()
    all_species = loader.get_all_species()

    headers = ["species_code", "jp_name"] + [k for k in selected_keys if k not in ("species_code", "jp_name")]

    item_list = find_constants("ITEM_")

    # 参照シートに書き込むリスト（ref_key → 選択肢リスト、JP_LABEL_MAP を共有）
    _dropdown_src = {
        "type":         list(JP_LABEL_MAP.get("type1", {}).values()),
        "gender_ratio": list(JP_LABEL_MAP.get("gender_ratio", {}).values()),
        "growth_rate":  list(JP_LABEL_MAP.get("growth_rate",  {}).values()),
        "egg_group":    list(JP_LABEL_MAP.get("egg_group1",   {}).values()),
        "ability":      list(JP_LABEL_MAP.get("ability1",     {}).values()),
        "no_flip":      list(JP_LABEL_MAP.get("no_flip",      {}).values()),
        "item":         [JP_LABEL_MAP.get("item1", {}).get(v, v) for v in item_list],
    }

    # フィールドキー → 参照リストキー
    _key_to_ref = {
        "type1": "type",       "type2": "type",
        "egg_group1": "egg_group", "egg_group2": "egg_group",
        "ability1":   "ability",   "ability2":   "ability",   "hidden_ability": "ability",
        "item1":      "item",      "item2":      "item",
        "gender_ratio": "gender_ratio",
        "growth_rate":  "growth_rate",
        "no_flip":      "no_flip",
    }

    wb = openpyxl.Workbook()
    ws_data = wb.active
    ws_data.title = "データ"

    # ヘッダー行（色付き + コメント注釈）
    hdr_fill = PatternFill(fill_type="solid", fgColor="1F6FEB")
    hdr_font = Font(bold=True, color="FFFFFF")
    for col_i, h in enumerate(headers, 1):
        cell = ws_data.cell(row=1, column=col_i, value=h)
        cell.fill = hdr_fill
        cell.font = hdr_font
        desc = FIELD_DESCRIPTIONS.get(h)
        if desc:
            cell.comment = Comment(desc, "DPE Tool")

    # 1行目（ヘッダー）を固定表示にする
    ws_data.freeze_panes = "A2"

    # データ行を出力（エラー行は別途収集する）
    count = 0
    error_rows = []   # [(row_values, error_message), ...]
    for entry in all_species:
        try:
            data = loader.load(entry["macro"], entry["species_code"])
            row = [to_japanese(k, data.get(k, "")) for k in headers]
            ws_data.append(row)
            count += 1
        except Exception as exc:
            partial_row = [entry.get("species_code", ""), entry.get("macro", "")]
            partial_row += [""] * (len(headers) - 2)
            error_rows.append((partial_row, str(exc)))

    errors = len(error_rows)

    total_rows = count
    # 将来の行追加を考慮して余裕を持ったValidation範囲を設定する
    dv_max_row = max(total_rows + 1, 3000)

    # 参照シートを作成してプルダウン用リストを書き込む
    ws_ref = wb.create_sheet("参照")
    ref_col_map = {}  # ref_key → 参照シートの列レター

    for ref_col_i, (ref_key, options) in enumerate(_dropdown_src.items(), 1):
        if not options:
            continue
        ws_ref.cell(row=1, column=ref_col_i, value=ref_key)
        for row_i, val in enumerate(options, 2):
            ws_ref.cell(row=row_i, column=ref_col_i, value=val)
        ref_col_map[ref_key] = get_column_letter(ref_col_i)

    # データシートの各列にDataValidationを設定する
    for col_i, key in enumerate(headers, 1):
        if key not in EXCEL_DROPDOWN_FIELDS:
            continue
        ref_key = _key_to_ref.get(key)
        ref_c   = ref_col_map.get(ref_key)
        if not ref_c:
            continue

        options    = _dropdown_src[ref_key]
        col_letter = get_column_letter(col_i)
        num_opts   = len(options)
        formula    = "'参照'!${}$2:${}${}".format(ref_c, ref_c, num_opts + 1)

        dv = DataValidation(type="list", formula1=formula, allow_blank=True, showDropDown=False)
        ws_data.add_data_validation(dv)
        dv.add("{}2:{}{}".format(col_letter, col_letter, dv_max_row))

    # データシートの列幅を自動調整する
    for col_cells in ws_data.columns:
        max_len = max((len(str(c.value or "")) for c in col_cells), default=8)
        ws_data.column_dimensions[col_cells[0].column_letter].width = min(max_len + 2, 40)

    wb.save(output_path)

    # エラー行があれば別ファイルへ書き出す
    error_file_path = None
    if error_rows:
        from pathlib import Path as _Path
        stem = _Path(output_path).stem
        error_file_path = str(_Path(output_path).with_name(stem + "_errors.xlsx"))

        wb_err = openpyxl.Workbook()
        ws_err = wb_err.active
        ws_err.title = "エラー一覧"

        # ヘッダー行（元の列 + Error理由）
        err_headers = headers + ["Error理由"]
        err_hdr_fill = PatternFill(fill_type="solid", fgColor="CC2200")
        err_hdr_font = Font(bold=True, color="FFFFFF")
        for col_i, h in enumerate(err_headers, 1):
            cell = ws_err.cell(row=1, column=col_i, value=h)
            cell.fill = err_hdr_fill
            cell.font = err_hdr_font
        ws_err.freeze_panes = "A2"

        # エラー行を書き込む
        for row_vals, err_msg in error_rows:
            ws_err.append(row_vals + [err_msg])

        # 列幅を自動調整する
        for col_cells in ws_err.columns:
            max_len = max((len(str(c.value or "")) for c in col_cells), default=8)
            ws_err.column_dimensions[col_cells[0].column_letter].width = min(max_len + 2, 50)

        wb_err.save(error_file_path)

    return count, errors, error_file_path


#-------------------------------------------------------------------------------
# エクスポートアプリ本体
#-------------------------------------------------------------------------------
class CsvExportApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("INUNU One Editor - データリストのエクスポート")
        self.geometry("680x540")
        self.resizable(False, True)
        if APP_ICON.exists():
            try:
                self.iconbitmap(str(APP_ICON))
            except Exception:
                pass
        self.check_vars = {key: tk.BooleanVar(value=True) for key, _, _ in ALL_FIELDS}
        self.excel_var  = tk.BooleanVar(value=False)
        self._create_widgets()

    #-------------------------------------------------------------------------------
    # ウィジェット全体を構築する処理
    #-------------------------------------------------------------------------------
    def _create_widgets(self):
        top = ttk.Frame(self, padding=(10, 10, 10, 4))
        top.pack(fill="x")

        ttk.Label(top, text="対象ファイルでフィルタ:").pack(side="left")
        self.filter_var = tk.StringVar(value="(すべて)")
        cb = ttk.Combobox(top, textvariable=self.filter_var, values=H_FILE_GROUPS, width=18, state="readonly")
        cb.pack(side="left", padx=6)
        cb.bind("<<ComboboxSelected>>", lambda _: self._refresh_list())

        ttk.Label(top, text="検索:").pack(side="left", padx=(16, 0))
        self.search_var = tk.StringVar()
        self.search_var.trace_add("write", lambda *_: self._refresh_list())
        ttk.Entry(top, textvariable=self.search_var, width=16).pack(side="left", padx=4)

        lf = ttk.LabelFrame(self, text="エクスポートする項目を選択", padding=8)
        lf.pack(fill="both", expand=True, padx=10, pady=4)

        ttk.Label(
            lf,
            text="※ ポケモンコード (species_code) と名前 (jp_name) は常に先頭列に出力されます。",
            foreground="#5b626b"
        ).pack(anchor="w", pady=(0, 4))

        container = ttk.Frame(lf)
        container.pack(fill="both", expand=True)

        vsb = ttk.Scrollbar(container)
        vsb.pack(side="right", fill="y")

        self.canvas = tk.Canvas(container, yscrollcommand=vsb.set, bd=0, highlightthickness=0)
        self.canvas.pack(side="left", fill="both", expand=True)
        vsb.config(command=self.canvas.yview)

        self.cb_frame = ttk.Frame(self.canvas)
        self._cw = self.canvas.create_window((0, 0), window=self.cb_frame, anchor="nw")
        self.cb_frame.bind(
            "<Configure>",
            lambda _: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )
        self.canvas.bind(
            "<Configure>",
            lambda e: self.canvas.itemconfig(self._cw, width=e.width)
        )

        self._refresh_list()

        btn_row = ttk.Frame(lf)
        btn_row.pack(fill="x", pady=(6, 0))
        ttk.Button(btn_row, text="全選択", command=self._select_all).pack(side="left", padx=2)
        ttk.Button(btn_row, text="全解除", command=self._clear_all).pack(side="left", padx=2)

        bot = ttk.Frame(self, padding=(10, 6, 10, 10))
        bot.pack(fill="x")

        self.status_var = tk.StringVar()
        ttk.Label(bot, textvariable=self.status_var, foreground="#5b626b").pack(side="left")
        ttk.Button(bot, text="エクスポート", command=self._do_export).pack(side="right")
        ttk.Checkbutton(
            bot,
            text="Excel形式でエクスポート (.xlsx)  ※プルダウン・注釈付き",
            variable=self.excel_var
        ).pack(side="right", padx=(0, 10))

    #-------------------------------------------------------------------------------
    # フィルター・検索に合わせてチェックボックスを再描画する処理
    #-------------------------------------------------------------------------------
    def _refresh_list(self):
        for w in self.cb_frame.winfo_children():
            w.destroy()

        filt   = self.filter_var.get()
        search = self.search_var.get().lower()

        row = 0
        for key, display, group in ALL_FIELDS:
            if filt != "(すべて)" and group != filt:
                continue
            if search and search not in key.lower() and search not in display.lower():
                continue
            ttk.Checkbutton(
                self.cb_frame,
                text="{} ({})".format(display, key),
                variable=self.check_vars[key]
            ).grid(row=row, column=0, sticky="w", padx=4, pady=1)
            row += 1

    def _select_all(self):
        filt = self.filter_var.get()
        for key, _, group in ALL_FIELDS:
            if filt == "(すべて)" or group == filt:
                self.check_vars[key].set(True)

    def _clear_all(self):
        filt = self.filter_var.get()
        for key, _, group in ALL_FIELDS:
            if filt == "(すべて)" or group == filt:
                self.check_vars[key].set(False)

    #-------------------------------------------------------------------------------
    # エクスポートを実行してリザルトダイアログを表示する処理
    #-------------------------------------------------------------------------------
    def _do_export(self):
        selected = [key for key, _, _ in ALL_FIELDS if self.check_vars[key].get()]
        if not selected:
            messagebox.showwarning("警告", "エクスポートする項目を1つ以上選択してください。")
            return

        use_excel = self.excel_var.get()

        if use_excel:
            output_path = filedialog.asksaveasfilename(
                title="Excelファイルの保存先を選択",
                defaultextension=".xlsx",
                filetypes=[("Excel files", "*.xlsx"), ("All files", "*.*")]
            )
        else:
            output_path = filedialog.asksaveasfilename(
                title="CSVの保存先を選択",
                defaultextension=".csv",
                filetypes=[("CSV files", "*.csv"), ("All files", "*.*")]
            )

        if not output_path:
            return

        self.status_var.set("エクスポート中...")
        self.update()

        try:
            if use_excel:
                count, errors, error_file = export_excel(output_path, selected)
            else:
                count, errors = export_csv(output_path, selected)
                error_file = None
        except Exception as exc:
            messagebox.showerror("エラー", str(exc))
            self.status_var.set("")
            return

        self.status_var.set("完了: {} 件".format(count))
        self._show_result(output_path, count, errors, error_file)

    #-------------------------------------------------------------------------------
    # Salesforce Data Loader風のリザルトウィンドウを表示する処理
    #-------------------------------------------------------------------------------
    def _show_result(self, output_path, count, errors, error_file=None):
        win = tk.Toplevel(self)
        win.title("Operation Finished")
        win.resizable(False, False)
        win.grab_set()

        msg = (
            "The operation has fully completed.\n"
            "There were {} successful extractions and {} errors.".format(count, errors)
        )
        if error_file:
            msg += "\n\nエラー行を別ファイルに出力しました。"
        ttk.Label(win, text=msg, padding=20).pack()

        ttk.Separator(win, orient="horizontal").pack(fill="x")

        btn_frame = ttk.Frame(win, padding=(0, 8, 12, 12))
        btn_frame.pack(anchor="e")

        if error_file:
            ttk.Button(
                btn_frame, text="View Errors",
                command=lambda: self._open_file(error_file)
            ).pack(side="left", padx=4)

        ttk.Button(
            btn_frame, text="View Extraction",
            command=lambda: self._open_file(output_path)
        ).pack(side="left", padx=4)
        ttk.Button(btn_frame, text="OK", command=win.destroy).pack(side="left", padx=4)

    #-------------------------------------------------------------------------------
    # エクスプローラで出力ファイルを開く処理
    #-------------------------------------------------------------------------------
    def _open_file(self, path):
        try:
            subprocess.Popen(["explorer", "/select,", path])
        except Exception:
            pass


if __name__ == "__main__":
    CsvExportApp().mainloop()
