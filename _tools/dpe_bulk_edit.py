#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 作成者: C2H4

import csv
import re
import shutil
import sys
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from pathlib import Path

TOOL_DIR = Path(__file__).resolve().parent
APP_DIR = TOOL_DIR.parent if TOOL_DIR.name == "_tools" else TOOL_DIR

sys.path.insert(0, str(TOOL_DIR))
from dpe_dependencies import import_optional
from dpe_species_tool import (
    ROOT, read_text, write_text, load_species, save_species,
    parse_state, make_backup, restore_backup, TEXT_FILES,
    from_japanese,
)
APP_ICON = TOOL_DIR / "Inunuwan.ico"

# インポートで対応するフィールドの定義リスト (フィールドキー, 表示名)
IMPORTABLE_FIELDS = [
    ("species_code",  "ポケモンコード"),
    ("jp_name",       "表示名"),
    ("macro",         "SPECIES_名"),
    ("dex_no",        "全国図鑑番号"),
    ("sprite_no",     "画像番号"),
    ("sprite_name",   "画像名サフィックス"),
    ("hp",            "HP"),
    ("attack",        "攻撃"),
    ("defense",       "防御"),
    ("sp_attack",     "特攻"),
    ("sp_defense",    "特防"),
    ("speed",         "素早さ"),
    ("type1",         "タイプ1"),
    ("type2",         "タイプ2"),
    ("catch_rate",    "捕獲率"),
    ("exp_yield",     "経験値"),
    ("ev_hp",         "努力値HP"),
    ("ev_attack",     "努力値攻撃"),
    ("ev_defense",    "努力値防御"),
    ("ev_sp_attack",  "努力値特攻"),
    ("ev_sp_defense", "努力値特防"),
    ("ev_speed",      "努力値素早さ"),
    ("item1",         "道具1"),
    ("item2",         "道具2"),
    ("gender_ratio",  "性別"),
    ("egg_cycles",    "孵化歩数"),
    ("friendship",    "なつき"),
    ("growth_rate",   "成長"),
    ("egg_group1",    "タマゴ1"),
    ("egg_group2",    "タマゴ2"),
    ("ability1",      "特性1"),
    ("ability2",      "特性2"),
    ("hidden_ability","隠れ特性"),
    ("safari_flee",   "サファリ"),
    ("no_flip",       "noFlip"),
    ("height",        "高さ"),
    ("weight",        "重さ"),
    ("category",      "分類"),
    ("dex_text",      "図鑑説明文"),
]

FIELD_KEY_MAP = {key: display for key, display in IMPORTABLE_FIELDS}

# 整数に変換するフィールドのセット
_INT_FIELDS = {
    "species_code", "dex_no", "hp", "attack", "defense",
    "sp_attack", "sp_defense", "speed", "catch_rate", "exp_yield",
    "ev_hp", "ev_attack", "ev_defense", "ev_sp_attack", "ev_sp_defense", "ev_speed",
    "egg_cycles", "friendship", "safari_flee", "height", "weight",
}

# 新規スペシーズ作成時のデフォルト値
_DEFAULT_NEW_SPECIES = {
    "front_png": "", "back_png": "", "icon_png": "",
    "hp": 50, "attack": 50, "defense": 50,
    "sp_attack": 50, "sp_defense": 50, "speed": 50,
    "type1": "NORMAL", "type2": "NORMAL",
    "catch_rate": 45, "exp_yield": 64,
    "ev_hp": 0, "ev_attack": 0, "ev_defense": 0,
    "ev_sp_attack": 0, "ev_sp_defense": 0, "ev_speed": 0,
    "item1": "NONE", "item2": "NONE",
    "gender_ratio": "PERCENT_FEMALE(50)",
    "egg_cycles": 20, "friendship": 70,
    "growth_rate": "MEDIUM_FAST",
    "egg_group1": "UNDISCOVERED", "egg_group2": "UNDISCOVERED",
    "ability1": "NONE", "ability2": "NONE", "hidden_ability": "NONE",
    "safari_flee": 0, "no_flip": "FALSE",
    "height": 10, "weight": 100,
    "category": "_SPACE, _SPACE, _SPACE, _SPACE, _SPACE, _SPACE",
    "dex_text": "------",
    "dex_no": 0, "sprite_no": "000", "sprite_name": "",
    "jp_name": "？？？", "macro": "",
}

# to_japanese / from_japanese は dpe_species_tool からインポート済み

# 画像種別ごとのサブフォルダ・プレフィックス定義
IMAGE_TYPES = [
    ("frontspr", "正面 (frontspr)",    "graphics/frontspr", "gFrontSprite"),
    ("backspr",  "背面 (backspr)",     "graphics/backspr",  "gBackShinySprite"),
    ("pokeicon", "アイコン (pokeicon)", "graphics/pokeicon", "gIconSprite"),
]


#-------------------------------------------------------------------------------
# CSVヘッダーからフィールドキーを自動推定する処理
#-------------------------------------------------------------------------------
def auto_map_header(header):
    clean = header.strip().lower().replace(" ", "_").replace("-", "_")
    for key, display in IMPORTABLE_FIELDS:
        if clean == key.lower() or clean == display.lower():
            return key
    if clean in ("id", "code"):
        return "species_code"
    if clean in ("name",):
        return "jp_name"
    return ""


#-------------------------------------------------------------------------------
# Excel セルの値を文字列へ統一変換する処理（None・float対応）
#-------------------------------------------------------------------------------
def _to_str(v):
    if v is None:
        return ""
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v)


#-------------------------------------------------------------------------------
# CSV または Excel ファイルからヘッダーとデータ行を読み込む処理
#-------------------------------------------------------------------------------
def load_file(path):
    ext = Path(path).suffix.lower()
    if ext in (".xlsx", ".xls"):
        openpyxl = import_optional("openpyxl")
        wb = openpyxl.load_workbook(path, data_only=True)
        # 「データ」シートを優先して選択する（参照シートがactiveになっていた場合の対策）
        if "データ" in wb.sheetnames:
            ws = wb["データ"]
        else:
            ws = wb.worksheets[0]
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            return [], []
        headers  = [_to_str(c) for c in rows[0]]
        data_rows = [[_to_str(v) for v in row] for row in rows[1:]]
        return headers, data_rows
    else:
        # CSV (UTF-8 BOM / UTF-8)
        for enc in ("utf-8-sig", "utf-8", "cp932"):
            try:
                with open(path, newline="", encoding=enc) as f:
                    rows = list(csv.reader(f))
                if not rows:
                    return [], []
                return rows[0], rows[1:]
            except UnicodeDecodeError:
                continue
        raise RuntimeError("ファイルの文字コードを判別できませんでした。UTF-8 または Shift-JIS で保存してください。")


#-------------------------------------------------------------------------------
# sprite_no → sprite_name の対応表をFront_Pic_Tableから構築する処理
#-------------------------------------------------------------------------------
def build_sprite_name_map():
    text = read_text("src/Front_Pic_Table.c")
    matches = re.findall(r"gFrontSprite(\d+)([A-Za-z0-9_]+)Tiles", text)
    return {int(no): name for no, name in matches}


#-------------------------------------------------------------------------------
# 画像ファイル名からスプライト番号を取得する処理
#-------------------------------------------------------------------------------
def extract_sprite_no(filename):
    m = re.search(r"\d+", filename)
    return int(m.group()) if m else None


#-------------------------------------------------------------------------------
# インポートデータのフィールド値を保存用に整形する処理
#-------------------------------------------------------------------------------
def _prepare_field(key, raw):
    # 日本語→英語逆変換
    val = from_japanese(key, raw)
    # 整数フィールドの型変換
    if key in _INT_FIELDS and val != "":
        try:
            val = int(float(val))
        except (ValueError, TypeError):
            pass
    return val


#-------------------------------------------------------------------------------
# データインポートタブ
#-------------------------------------------------------------------------------
class DataImportTab(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, padding=10)
        self.file_path = tk.StringVar()
        self.headers   = []
        self.map_vars  = []
        self._create_widgets()

    #-------------------------------------------------------------------------------
    # データインポートタブのウィジェットを構築する処理
    #-------------------------------------------------------------------------------
    def _create_widgets(self):
        # ファイル選択行
        file_row = ttk.Frame(self)
        file_row.pack(fill="x", pady=(0, 6))
        ttk.Label(file_row, text="ファイル (.csv / .xlsx):").pack(side="left")
        ttk.Entry(file_row, textvariable=self.file_path, width=46).pack(side="left", padx=6)
        ttk.Button(file_row, text="参照", command=self._browse_file).pack(side="left")
        ttk.Button(file_row, text="読込", command=self._load_file).pack(side="left", padx=(4, 0))

        # マッピングテーブルエリア
        lf = ttk.LabelFrame(self, text="列マッピング（ファイル列 → 対応フィールド）", padding=8)
        lf.pack(fill="both", expand=True, pady=4)

        hdr = ttk.Frame(lf)
        hdr.pack(fill="x")
        ttk.Label(hdr, text="ファイル列名", width=28, anchor="w").pack(side="left", padx=4)
        ttk.Label(hdr, text="対応フィールド", width=34, anchor="w").pack(side="left", padx=4)
        ttk.Separator(lf, orient="horizontal").pack(fill="x", pady=4)

        container = ttk.Frame(lf)
        container.pack(fill="both", expand=True)

        vsb = ttk.Scrollbar(container)
        vsb.pack(side="right", fill="y")

        self.canvas = tk.Canvas(container, yscrollcommand=vsb.set, bd=0, highlightthickness=0)
        self.canvas.pack(side="left", fill="both", expand=True)
        vsb.config(command=self.canvas.yview)

        self.map_frame = ttk.Frame(self.canvas)
        self._cw = self.canvas.create_window((0, 0), window=self.map_frame, anchor="nw")
        self.map_frame.bind(
            "<Configure>",
            lambda _: self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        )
        self.canvas.bind(
            "<Configure>",
            lambda e: self.canvas.itemconfig(self._cw, width=e.width)
        )

        btn_row = ttk.Frame(lf)
        btn_row.pack(fill="x", pady=(6, 0))
        ttk.Button(btn_row, text="自動マッピング", command=self._auto_map).pack(side="left", padx=2)

        # 下段
        bot = ttk.Frame(self)
        bot.pack(fill="x", pady=(6, 0))
        self.status_var = tk.StringVar()
        ttk.Label(bot, textvariable=self.status_var, foreground="#5b626b").pack(side="left")
        ttk.Button(bot, text="インポート実行", command=self._do_import).pack(side="right")

    def _browse_file(self):
        path = filedialog.askopenfilename(
            title="インポートするファイルを選択",
            filetypes=[
                ("対応ファイル", "*.csv *.xlsx"),
                ("CSV files", "*.csv"),
                ("Excel files", "*.xlsx"),
                ("All files", "*.*"),
            ]
        )
        if path:
            self.file_path.set(path)
            self._load_file()

    #-------------------------------------------------------------------------------
    # ファイルを読み込んでヘッダーを取得しマッピング行を生成する処理
    #-------------------------------------------------------------------------------
    def _load_file(self):
        path = self.file_path.get().strip()
        if not path:
            messagebox.showerror("エラー", "ファイルを指定してください。")
            return
        try:
            self.headers, self._rows = load_file(path)
        except Exception as exc:
            messagebox.showerror("エラー", "ファイルの読み込みに失敗しました:\n{}".format(exc))
            return

        for w in self.map_frame.winfo_children():
            w.destroy()
        self.map_vars = []

        field_choices = ["(マッピングなし)"] + [
            "{} ({})".format(display, key) for key, display in IMPORTABLE_FIELDS
        ]

        for i, header in enumerate(self.headers):
            var = tk.StringVar(value="(マッピングなし)")
            self.map_vars.append(var)
            ttk.Label(self.map_frame, text=header, width=28, anchor="w").grid(
                row=i, column=0, sticky="w", padx=4, pady=2
            )
            ttk.Combobox(
                self.map_frame, textvariable=var,
                values=field_choices, width=34, state="readonly"
            ).grid(row=i, column=1, sticky="w", padx=4, pady=2)

        self._auto_map()
        self.status_var.set("{} 列を読み込みました。".format(len(self.headers)))

    #-------------------------------------------------------------------------------
    # ヘッダー名からフィールドを自動推定してマッピングをセットする処理
    #-------------------------------------------------------------------------------
    def _auto_map(self):
        for i, header in enumerate(self.headers):
            if i >= len(self.map_vars):
                break
            key = auto_map_header(header)
            if key and key in FIELD_KEY_MAP:
                display = FIELD_KEY_MAP[key]
                self.map_vars[i].set("{} ({})".format(display, key))

    #-------------------------------------------------------------------------------
    # マッピングに基づいてデータをDPEファイルへ一括インポートする処理
    #-------------------------------------------------------------------------------
    def _do_import(self):
        path = self.file_path.get().strip()
        if not path or not self.headers:
            messagebox.showerror("エラー", "ファイルを先に読み込んでください。")
            return

        # マッピング列 → フィールドキー
        col_to_key = {}
        for i, var in enumerate(self.map_vars):
            val = var.get()
            if val == "(マッピングなし)":
                continue
            m = re.search(r"\(([^)]+)\)$", val)
            if m:
                col_to_key[i] = m.group(1)

        if not col_to_key:
            messagebox.showerror("エラー", "有効なマッピングが1つもありません。")
            return

        if "species_code" not in col_to_key.values():
            messagebox.showerror("エラー", "ポケモンコード (species_code) 列のマッピングが必要です。")
            return

        rows = getattr(self, "_rows", [])
        if not rows:
            try:
                _, rows = load_file(path)
            except Exception as exc:
                messagebox.showerror("エラー", "ファイルの読み込みに失敗しました:\n{}".format(exc))
                return

        count = 0
        error_rows = []   # [(original_row, error_msg), ...]

        backup = make_backup(TEXT_FILES)
        try:
            for row_idx, row in enumerate(rows, start=2):
                # 列マッピングに従ってフィールドを取得
                raw_data = {}
                for col_i, key in col_to_key.items():
                    if col_i < len(row):
                        raw_data[key] = row[col_i]

                # ポケモンコードの取得と型変換
                code_raw = raw_data.get("species_code", "")
                if code_raw == "":
                    continue  # 空行はスキップ
                try:
                    if isinstance(code_raw, (int, float)):
                        code = int(code_raw)
                    else:
                        code = int(str(code_raw).strip(), 0)
                except Exception:
                    error_rows.append((row, "ポケモンコードが無効: {}".format(code_raw)))
                    continue

                # 既存データを読み込む（なければデフォルト値で新規作成）
                existing = load_species(code)
                is_new = existing is None
                if is_new:
                    existing = dict(_DEFAULT_NEW_SPECIES)
                    existing["species_code"] = code

                # 各フィールドを日本語→英語逆変換＋型変換してから上書き
                for key, raw_val in raw_data.items():
                    if raw_val == "":
                        continue
                    existing[key] = _prepare_field(key, raw_val)

                # species_code は必ず int
                existing["species_code"] = int(existing["species_code"])

                # dex_no も int変換
                for k in ("dex_no",):
                    if k in existing and existing[k] != "":
                        try:
                            existing[k] = int(existing[k])
                        except (ValueError, TypeError):
                            pass

                # 分類フィールドに{}を自動付与
                cat = existing.get("category", "")
                if cat and not (cat.startswith("{") and cat.endswith("}")):
                    existing["category"] = "{" + cat + "}"

                # 新規スペシーズの必須フィールドチェック
                if is_new:
                    missing = [k for k in ("macro", "jp_name", "sprite_no", "sprite_name")
                               if not str(existing.get(k, "")).strip()]
                    if missing:
                        error_rows.append((row,
                            "新規ポケモンコード {} の必須項目が不足: {}".format(
                                code, ", ".join(missing))))
                        continue

                try:
                    save_species(existing)
                    count += 1
                except Exception as exc:
                    error_rows.append((row, "保存失敗: {}".format(exc)))

        except Exception as exc:
            restore_backup(backup)
            messagebox.showerror("エラー", "インポート中に重大なエラーが発生しました:\n{}".format(exc))
            return

        errors = len(error_rows)
        self.status_var.set("完了: {} 件処理、{} 件エラー".format(count, errors))

        # エラーがあればエラーファイルを生成する
        error_file = None
        if error_rows:
            error_file = self._write_error_file(path, error_rows)

        # 完了ダイアログ
        detail = "インポートが完了しました。\n処理: {} 件 / エラー: {} 件".format(count, errors)
        if error_file:
            detail += "\n\nエラー行を別ファイルに出力しました:\n{}".format(error_file)
        elif error_rows:
            detail += "\n\n--- エラー詳細 ---\n"
            detail += "\n".join("{}: {}".format(r[0][:1], r[1]) for r in error_rows[:20])

        msg = messagebox.showinfo if not error_file else messagebox.showwarning
        msg("インポート完了", detail)

    #-------------------------------------------------------------------------------
    # エラー行を別ファイルへ書き出す処理
    #-------------------------------------------------------------------------------
    def _write_error_file(self, src_path, error_rows):
        from pathlib import Path as _Path
        src = _Path(src_path)
        stem = src.stem
        ext = src.suffix.lower()

        err_headers = self.headers + ["Error理由"]

        # Excel 形式で出力を試みる
        try:
            openpyxl = import_optional("openpyxl")
            from openpyxl.styles import Font, PatternFill

            out_path = str(src.with_name(stem + "_errors.xlsx"))
            wb = openpyxl.Workbook()
            ws = wb.active
            ws.title = "エラー一覧"

            hdr_fill = PatternFill(fill_type="solid", fgColor="CC2200")
            hdr_font = Font(bold=True, color="FFFFFF")
            for col_i, h in enumerate(err_headers, 1):
                cell = ws.cell(row=1, column=col_i, value=h)
                cell.fill = hdr_fill
                cell.font = hdr_font
            ws.freeze_panes = "A2"

            for orig_row, err_msg in error_rows:
                ws.append(list(orig_row) + [err_msg])

            for col_cells in ws.columns:
                max_len = max((len(str(c.value or "")) for c in col_cells), default=8)
                ws.column_dimensions[col_cells[0].column_letter].width = min(max_len + 2, 50)

            wb.save(out_path)
            return out_path

        except RuntimeError:
            # openpyxl がなければ CSV にフォールバック
            import csv
            out_path = str(src.with_name(stem + "_errors.csv"))
            with open(out_path, "w", newline="", encoding="utf-8-sig") as f:
                writer = csv.writer(f)
                writer.writerow(err_headers)
                for orig_row, err_msg in error_rows:
                    writer.writerow(list(orig_row) + [err_msg])
            return out_path

        except Exception:
            return None


#-------------------------------------------------------------------------------
# 画像一括インポートタブ
#-------------------------------------------------------------------------------
class ImageImportTab(ttk.Frame):
    def __init__(self, parent):
        super().__init__(parent, padding=10)
        self.src_vars = {}
        self._create_widgets()

    #-------------------------------------------------------------------------------
    # 画像インポートタブのウィジェットを構築する処理
    #-------------------------------------------------------------------------------
    def _create_widgets(self):
        ttk.Label(
            self,
            text=(
                "各画像種別のソースフォルダを指定してください。\n"
                "フォルダ内のPNGファイルを画像番号で照合し、自動でリネームして配置します。\n"
                "ファイル名の数字部分がスプライト番号として使用されます（例: 1401.png）。"
            ),
            foreground="#5b626b",
            justify="left"
        ).pack(anchor="w", pady=(0, 10))

        lf = ttk.LabelFrame(self, text="ソースフォルダ設定", padding=10)
        lf.pack(fill="x")

        for row_i, (type_key, type_label, dst_rel, name_prefix) in enumerate(IMAGE_TYPES):
            var = tk.StringVar()
            self.src_vars[type_key] = var
            ttk.Label(lf, text=type_label, width=22, anchor="w").grid(
                row=row_i, column=0, sticky="w", padx=4, pady=6
            )
            ttk.Entry(lf, textvariable=var, width=40).grid(
                row=row_i, column=1, sticky="we", padx=6, pady=6
            )
            ttk.Button(
                lf, text="参照",
                command=lambda v=var: self._browse_folder(v)
            ).grid(row=row_i, column=2, padx=4)

        bot = ttk.Frame(self)
        bot.pack(fill="x", pady=(16, 0))
        self.status_var = tk.StringVar()
        ttk.Label(bot, textvariable=self.status_var, foreground="#5b626b").pack(side="left")
        ttk.Button(bot, text="インポート実行", command=self._do_import).pack(side="right")

    def _browse_folder(self, var):
        folder = filedialog.askdirectory(title="ソースフォルダを選択")
        if folder:
            var.set(folder)

    #-------------------------------------------------------------------------------
    # 指定フォルダのPNGを番号照合してgraphicsフォルダへリネームコピーする処理
    #-------------------------------------------------------------------------------
    def _do_import(self):
        sprite_map = build_sprite_name_map()
        if not sprite_map:
            messagebox.showerror("エラー", "Front_Pic_Table.c からスプライト情報を読み込めませんでした。")
            return

        total = 0
        errors = 0
        error_msgs = []

        for type_key, type_label, dst_rel, name_prefix in IMAGE_TYPES:
            src_folder = self.src_vars[type_key].get().strip()
            if not src_folder:
                continue

            src_path = Path(src_folder)
            if not src_path.is_dir():
                error_msgs.append("{}: フォルダが見つかりません - {}".format(type_label, src_folder))
                errors += 1
                continue

            dst_path = ROOT / dst_rel

            for png_file in sorted(src_path.glob("*.png")):
                sprite_no = extract_sprite_no(png_file.stem)
                if sprite_no is None:
                    continue

                sprite_name = sprite_map.get(sprite_no)
                if not sprite_name:
                    error_msgs.append(
                        "{}: スプライト番号 {} に対応するポケモンが見つかりません ({})".format(
                            type_label, sprite_no, png_file.name
                        )
                    )
                    errors += 1
                    continue

                new_name = "{}{}{}.png".format(name_prefix, sprite_no, sprite_name)
                dst_file = dst_path / new_name
                try:
                    shutil.copy2(str(png_file), str(dst_file))
                    total += 1
                except Exception as exc:
                    error_msgs.append("{}: コピー失敗 {} → {} ({})".format(
                        type_label, png_file.name, new_name, exc
                    ))
                    errors += 1

        self.status_var.set("完了: {} 件コピー、{} 件エラー".format(total, errors))

        detail = "画像インポートが完了しました。\nコピー: {} 件 / エラー: {} 件".format(total, errors)
        if error_msgs:
            detail += "\n\n--- エラー詳細 ---\n" + "\n".join(error_msgs[:20])
            if len(error_msgs) > 20:
                detail += "\n... 他 {} 件".format(len(error_msgs) - 20)
        messagebox.showinfo("インポート完了", detail)


#-------------------------------------------------------------------------------
# データリストをインポートアプリ本体（タブ構成）
#-------------------------------------------------------------------------------
class BulkEditApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("INUNU One Editor - データリストをインポート")
        self.geometry("720x540")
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

        data_tab  = DataImportTab(nb)
        image_tab = ImageImportTab(nb)

        nb.add(data_tab,  text="  データ インポート  ")
        nb.add(image_tab, text="  画像インポート  ")


if __name__ == "__main__":
    BulkEditApp().mainloop()
