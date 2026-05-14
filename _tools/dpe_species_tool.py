#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import re
import shutil
from datetime import datetime
from pathlib import Path
import tkinter as tk
from tkinter import filedialog, messagebox, ttk


TOOL_DIR = Path(__file__).resolve().parent
APP_DIR = TOOL_DIR.parent if TOOL_DIR.name == "_tools" else TOOL_DIR
ROOT = Path(os.environ.get("DPE_PROJECT_ROOT", APP_DIR.parent)).resolve()
BACKUP_DIR = ROOT / "_species_tool_backups"
APP_ICON = TOOL_DIR / "Inunuwan.ico"

TEXT_FILES = [
    "include/species.h",
    "include/pokedex.h",
    "include/sprite_data.h",
    "src/Base_Stats.c",
    "src/Front_Pic_Table.c",
    "src/Back_Pic_Table.c",
    "src/Palette_Table.c",
    "src/Shiny_Palette_Table.c",
    "src/Icon_Table.c",
    "src/Pokedex_Data_Table.c",
    "src/Species_To_Pokdex_Table.c",
    "strings/Pokedex_Data.string",
    "strings/Pokemon_Name_Table.string",
]

COMBO_PREFIXES = {
    "type1": "TYPE_",
    "type2": "TYPE_",
    "item1": "ITEM_",
    "item2": "ITEM_",
    "growth_rate": "GROWTH_",
    "egg_group1": "EGG_GROUP_",
    "egg_group2": "EGG_GROUP_",
    "ability1": "ABILITY_",
    "ability2": "ABILITY_",
    "hidden_ability": "ABILITY_",
}

DISPLAY_LABELS = {
    "type1": {
        "NORMAL": "ノーマル", "FIGHTING": "かくとう", "FLYING": "ひこう", "POISON": "どく",
        "GROUND": "じめん", "ROCK": "いわ", "BUG": "むし", "GHOST": "ゴースト",
        "STEEL": "はがね", "MYSTERY": "？？？", "FIRE": "ほのお", "WATER": "みず",
        "GRASS": "くさ", "ELECTRIC": "でんき", "PSYCHIC": "エスパー", "ICE": "こおり",
        "DRAGON": "ドラゴン", "DARK": "あく", "FAIRY": "フェアリー", "STELLAR": "ステラ",
        "BLANK": "空欄", "ROOSTLESS": "はねやすめなし",
    },
    "gender_ratio": {
        "PERCENT_FEMALE(50)": "オス50% / メス50%",
        "PERCENT_FEMALE(12.5)": "オス87.5% / メス12.5%",
        "PERCENT_FEMALE(25)": "オス75% / メス25%",
        "PERCENT_FEMALE(75)": "オス25% / メス75%",
        "PERCENT_FEMALE(100)": "メスのみ",
        "PERCENT_FEMALE(0)": "オスのみ",
        "MON_GENDERLESS": "性別不明",
    },
    "growth_rate": {
        "MEDIUM_FAST": "標準", "ERRATIC": "不規則", "FLUCTUATING": "変動",
        "MEDIUM_SLOW": "やや遅い", "FAST": "早い", "SLOW": "遅い",
    },
    "egg_group1": {
        "NONE": "なし", "MONSTER": "怪獣", "WATER_1": "水中1", "BUG": "虫",
        "FLYING": "飛行", "FIELD": "陸上", "FAIRY": "妖精", "GRASS": "植物",
        "HUMAN_LIKE": "人型", "WATER_3": "水中3", "MINERAL": "鉱物",
        "AMORPHOUS": "不定形", "WATER_2": "水中2", "DITTO": "メタモン",
        "DRAGON": "ドラゴン", "UNDISCOVERED": "未発見",
    },
    "no_flip": {
        "FALSE": "反転する", "TRUE": "反転しない",
    },
}
DISPLAY_LABELS["type2"] = DISPLAY_LABELS["type1"]
DISPLAY_LABELS["egg_group2"] = DISPLAY_LABELS["egg_group1"]


def load_label_file(filename):
    labels = {}
    path = TOOL_DIR / filename
    if not path.exists():
        return labels
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        parts = line.split("\t", 1)
        if len(parts) == 2:
            labels[parts[0].strip()] = parts[1].strip()
    return labels


ABILITY_LABELS = load_label_file("ability_names_ja.tsv")
DISPLAY_LABELS["ability1"] = ABILITY_LABELS
DISPLAY_LABELS["ability2"] = ABILITY_LABELS
DISPLAY_LABELS["hidden_ability"] = ABILITY_LABELS

ITEM_LABELS = load_label_file("item_names_ja.tsv")
DISPLAY_LABELS["item1"] = ITEM_LABELS
DISPLAY_LABELS["item2"] = ITEM_LABELS

# カテゴリーコード（_mi など）と日本語かな・カタカナの対応表
# 小文字コード → ひらがな、大文字コード → カタカナ
CATEGORY_CODE_TO_KANA = {
    # ――― ひらがな（小文字コード）―――
    # 母音：_aa/_ii/_uu/_ee/_oo を使用（_a/_i 等の単体コードは不使用）
    "_aa":   "あ", "_ii":   "い", "_uu":   "う", "_ee":   "え", "_oo":   "お",
    "_ka":   "か", "_ki":   "き", "_ku":   "く", "_ke":   "け", "_ko":   "こ",
    "_sa":   "さ", "_si":   "し", "_su":   "す", "_se":   "せ", "_so":   "そ",
    "_ta":   "た", "_ti":   "ち", "_tu":   "つ", "_te":   "て", "_to":   "と",
    "_na":   "な", "_ni":   "に", "_nu":   "ぬ", "_ne":   "ね", "_no":   "の",
    "_ha":   "は", "_hi":   "ひ", "_hu":   "ふ", "_he":   "へ", "_ho":   "ほ",
    "_ma":   "ま", "_mi":   "み", "_mu":   "む", "_me":   "め", "_mo":   "も",
    "_ya":   "や",               "_yu":   "ゆ",               "_yo":   "よ",
    "_ra":   "ら", "_ri":   "り", "_ru":   "る", "_re":   "れ", "_ro":   "ろ",
    "_wa":   "わ",                                             "_wo":   "を",
    "_nn":   "ん",
    "_ga":   "が", "_gi":   "ぎ", "_gu":   "ぐ", "_ge":   "げ", "_go":   "ご",
    "_za":   "ざ", "_zi":   "じ", "_zu":   "ず", "_ze":   "ぜ", "_zo":   "ぞ",
    "_da":   "だ", "_di":   "ぢ", "_du":   "づ", "_de":   "で", "_do":   "ど",
    "_ba":   "ば", "_bi":   "び", "_bu":   "ぶ", "_be":   "べ", "_bo":   "ぼ",
    "_pa":   "ぱ", "_pi":   "ぴ", "_pu":   "ぷ", "_pe":   "ぺ", "_po":   "ぽ",
    "_xa":   "ぁ", "_xi":   "ぃ", "_xu":   "ぅ", "_xe":   "ぇ", "_xo":   "ぉ",
    "_xya":  "ゃ", "_xyu":  "ゅ", "_xyo":  "ょ", "_xtu":  "っ",
    # ――― カタカナ（大文字コード）―――
    "_AA":   "ア", "_II":   "イ", "_UU":   "ウ", "_EE":   "エ", "_OO":   "オ",
    "_KA":   "カ", "_KI":   "キ", "_KU":   "ク", "_KE":   "ケ", "_KO":   "コ",
    "_SA":   "サ", "_SI":   "シ", "_SU":   "ス", "_SE":   "セ", "_SO":   "ソ",
    "_TA":   "タ", "_TI":   "チ", "_TU":   "ツ", "_TE":   "テ", "_TO":   "ト",
    "_NA":   "ナ", "_NI":   "ニ", "_NU":   "ヌ", "_NE":   "ネ", "_NO":   "ノ",
    "_HA":   "ハ", "_HI":   "ヒ", "_HU":   "フ", "_HE":   "ヘ", "_HO":   "ホ",
    "_MA":   "マ", "_MI":   "ミ", "_MU":   "ム", "_ME":   "メ", "_MO":   "モ",
    "_YA":   "ヤ",               "_YU":   "ユ",               "_YO":   "ヨ",
    "_RA":   "ラ", "_RI":   "リ", "_RU":   "ル", "_RE":   "レ", "_RO":   "ロ",
    "_WA":   "ワ",                                             "_WO":   "ヲ",
    "_NN":   "ン",
    "_GA":   "ガ", "_GI":   "ギ", "_GU":   "グ", "_GE":   "ゲ", "_GO":   "ゴ",
    "_ZA":   "ザ", "_ZI":   "ジ", "_ZU":   "ズ", "_ZE":   "ゼ", "_ZO":   "ゾ",
    "_DA":   "ダ", "_DI":   "ヂ", "_DU":   "ヅ", "_DE":   "デ", "_DO":   "ド",
    "_BA":   "バ", "_BI":   "ビ", "_BU":   "ブ", "_BE":   "ベ", "_BO":   "ボ",
    "_PA":   "パ", "_PI":   "ピ", "_PU":   "プ", "_PE":   "ペ", "_PO":   "ポ",
    "_XA":   "ァ", "_XI":   "ィ", "_XU":   "ゥ", "_XE":   "ェ", "_XO":   "ォ",
    "_XYA":  "ャ", "_XYU":  "ュ", "_XYO":  "ョ", "_XTU":  "ッ",
    # ――― 共通記号 ―――
    "_HYPHEN": "ー",
    "_SPACE":  "　",
    # ――― 数字（全角表示）―――
    "_0": "０", "_1": "１", "_2": "２", "_3": "３", "_4": "４",
    "_5": "５", "_6": "６", "_7": "７", "_8": "８", "_9": "９",
    # ――― 英大文字（全角表示）―――
    # ※ _AA/_BA 等の2文字コードとは別物（_A は単独の英字A）
    "_A": "Ａ", "_B": "Ｂ", "_C": "Ｃ", "_D": "Ｄ", "_E": "Ｅ",
    "_F": "Ｆ", "_G": "Ｇ", "_H": "Ｈ", "_I": "Ｉ", "_J": "Ｊ",
    "_K": "Ｋ", "_L": "Ｌ", "_M": "Ｍ", "_N": "Ｎ", "_O": "Ｏ",
    "_P": "Ｐ", "_Q": "Ｑ", "_R": "Ｒ", "_S": "Ｓ", "_T": "Ｔ",
    "_U": "Ｕ", "_V": "Ｖ", "_W": "Ｗ", "_X": "Ｘ", "_Y": "Ｙ",
    "_Z": "Ｚ",
}

# 逆引き辞書（表示文字 → カテゴリーコード）
# ひらがな優先（同一文字への複数マッピングがある場合は小文字コードを使用）
_KANA_TO_CATEGORY_CODE = {}
for _code, _ch in CATEGORY_CODE_TO_KANA.items():
    if _ch not in _KANA_TO_CATEGORY_CODE:
        _KANA_TO_CATEGORY_CODE[_ch] = _code

# 半角英数字 → 全角への変換テーブル（ユーザー入力の正規化用）
_HALF_TO_FULL = {}
for _c in "0123456789":
    _HALF_TO_FULL[_c] = chr(ord("０") + ord(_c) - ord("0"))
for _c in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
    _HALF_TO_FULL[_c] = chr(ord("Ａ") + ord(_c) - ord("A"))


#-------------------------------------------------------------------------------
# カテゴリーコード文字列（_mi, _ka, ...）を日本語かな表記に変換する処理
#-------------------------------------------------------------------------------
def category_to_kana(category_str):
    tokens = [t.strip() for t in str(category_str).split(",") if t.strip()]
    result = []
    for t in tokens:
        ch = CATEGORY_CODE_TO_KANA.get(t)
        if ch is not None:
            result.append(ch)
        elif t:
            result.append("[{}]".format(t))  # 未知コードは [] で囲んで表示
    return "".join(result)


#-------------------------------------------------------------------------------
# 日本語かな表記をカテゴリーコード文字列（6要素固定）に変換する処理
#-------------------------------------------------------------------------------
def kana_to_category(kana_str):
    # 半角英数字・スペースを全角に正規化する
    normalized = "".join(_HALF_TO_FULL.get(ch, ch) for ch in str(kana_str))
    normalized = normalized.replace(" ", "　")
    codes = []
    for ch in normalized:
        code = _KANA_TO_CATEGORY_CODE.get(ch)
        if code:
            codes.append(code)
    # 6要素になるよう _SPACE でパディングする
    while len(codes) < 6:
        codes.append("_SPACE")
    return ", ".join(codes[:6])


# CSV/Excel 出力時に日本語ラベルへ変換するフィールドのマッピング
JP_LABEL_MAP = {
    "type1":          DISPLAY_LABELS.get("type1", {}),
    "type2":          DISPLAY_LABELS.get("type2", {}),
    "gender_ratio":   DISPLAY_LABELS.get("gender_ratio", {}),
    "growth_rate":    DISPLAY_LABELS.get("growth_rate", {}),
    "egg_group1":     DISPLAY_LABELS.get("egg_group1", {}),
    "egg_group2":     DISPLAY_LABELS.get("egg_group2", {}),
    "no_flip":        DISPLAY_LABELS.get("no_flip", {}),
    "ability1":       ABILITY_LABELS,
    "ability2":       ABILITY_LABELS,
    "hidden_ability": ABILITY_LABELS,
    "item1":          ITEM_LABELS,
    "item2":          ITEM_LABELS,
}

# 日本語→英語の逆引きマッピング
_REVERSE_JP_MAP = {
    key: {v: k for k, v in labels.items()}
    for key, labels in JP_LABEL_MAP.items()
    if labels
}


#-------------------------------------------------------------------------------
# フィールド値を日本語ラベルへ変換する処理（CSV/Excelエクスポート・表示用）
#-------------------------------------------------------------------------------
def to_japanese(key, raw_value):
    if key == "category" and raw_value:
        return category_to_kana(raw_value)
    label_dict = JP_LABEL_MAP.get(key)
    if label_dict and raw_value:
        jp = label_dict.get(str(raw_value).strip())
        if jp:
            return jp
    return raw_value


#-------------------------------------------------------------------------------
# 日本語ラベルを英語定数（プレフィックスなし）へ変換する処理（インポート用）
#-------------------------------------------------------------------------------
def from_japanese(key, value):
    if not value:
        return value
    if key == "category":
        return kana_to_category(value)
    rev = _REVERSE_JP_MAP.get(key, {})
    return rev.get(str(value).strip(), str(value))


PLACEHOLDERS = {
    "macro": "例: EXAMPLE_MON",
    "sprite_name": "例: ExampleMon",
    "jp_name": "例: サンプル",
    "dex_no": "例: 1026",
    "sprite_no": "例: 1402",
    "category": "例: みかくにん　",
    "height": "例: 7",
    "weight": "例: 69",
    "hp": "例: 50",
    "attack": "例: 50",
    "defense": "例: 50",
    "sp_attack": "例: 50",
    "sp_defense": "例: 50",
    "speed": "例: 50",
    "catch_rate": "例: 255",
    "exp_yield": "例: 100",
    "egg_cycles": "例: 20",
    "friendship": "例: 70",
    "safari_flee": "例: 0",
    "ev_hp": "例: 0",
    "ev_attack": "例: 0",
    "ev_defense": "例: 0",
    "ev_sp_attack": "例: 0",
    "ev_sp_defense": "例: 0",
    "ev_speed": "例: 0",
    "front_png": "例: graphics/frontspr/gFrontSprite1402ExampleMon.png",
    "back_png": "例: graphics/backspr/gBackShinySprite1402ExampleMon.png",
    "icon_png": "例: graphics/pokeicon/gIconSprite1402ExampleMon.png",
}

DEX_TEXT_PLACEHOLDER = "例: 1ぎょうめ\\n2ぎょうめ\\n3ぎょうめ"


def read_text(rel_path):
    return (ROOT / rel_path).read_text(encoding="utf-8")


def write_text(rel_path, text):
    with (ROOT / rel_path).open("w", encoding="utf-8", newline="\n") as file:
        file.write(text)


def make_backup(paths):
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    target = BACKUP_DIR / stamp
    target.mkdir(parents=True, exist_ok=True)
    for rel in paths:
        src = ROOT / rel
        if src.exists():
            dst = target / rel
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(str(src), str(dst))
    return target


def restore_backup(backup_dir):
    for rel in TEXT_FILES:
        src = backup_dir / rel
        if src.exists():
            shutil.copy2(str(src), str(ROOT / rel))


def strip_prefix(value, prefix):
    value = value.strip()
    return value[len(prefix):] if value.startswith(prefix) else value


def add_prefix(value, prefix):
    value = value.strip()
    if not value:
        return ""
    return value if value.startswith(prefix) else prefix + value


def display_value(key, raw):
    raw = str(raw).strip()
    if not raw:
        return ""
    label = DISPLAY_LABELS.get(key, {}).get(raw)
    return "{} [{}]".format(label, raw) if label else raw


def internal_value(value):
    value = str(value).strip()
    match = re.search(r"\[([A-Z0-9_()\.]+)\]$", value)
    return match.group(1) if match else value


def pascal_from_macro(macro_name):
    return "".join(part[:1].upper() + part[1:].lower() for part in macro_name.split("_") if part)


def code_to_int(value):
    return int(value.strip(), 0)


def find_constants(prefix):
    values = []
    for rel in ["include/types.h", "include/items.h", "include/abilities.h", "include/base_stats.h"]:
        path = ROOT / rel
        if not path.exists():
            continue
        for match in re.finditer(r"\b{}([A-Z0-9_]+)\b".format(prefix), path.read_text(encoding="utf-8")):
            value = match.group(1)
            if value not in values:
                values.append(value)
    return values


def parse_state():
    species_h = read_text("include/species.h")
    species_defs = re.findall(r"^#define\s+(SPECIES_[A-Z0-9_]+)\s+(0x[0-9A-Fa-f]+|\d+)\s*$", species_h, re.M)
    valid_species = [(name, int(value, 0)) for name, value in species_defs if name != "SPECIES_"]
    max_species_name, max_species_code = max(valid_species, key=lambda item: item[1])

    pokedex_h = read_text("include/pokedex.h")
    dex_defs = re.findall(r"^#define\s+(NATIONAL_DEX_[A-Z0-9_]+)\s+(\d+)\s*$", pokedex_h, re.M)
    max_dex_name, max_dex_no = max(((name, int(value)) for name, value in dex_defs), key=lambda item: item[1])

    sprite_data = read_text("include/sprite_data.h")
    sprite_nums = [int(num) for num in re.findall(r"gFrontSprite(\d+)[A-Za-z0-9_]+Tiles", sprite_data)]
    max_sprite_no = max(sprite_nums)

    return {
        "max_species_name": max_species_name,
        "next_species_code": max_species_code + 1,
        "max_dex_name": max_dex_name,
        "next_dex_no": max_dex_no + 1,
        "next_sprite_no": max_sprite_no + 1,
    }


def species_by_code(code):
    text = read_text("include/species.h")
    matches = re.findall(r"^#define\s+SPECIES_([A-Z0-9_]+)\s+(0x[0-9A-Fa-f]+|\d+)\s*$", text, re.M)
    found = [name for name, value in matches if name and int(value, 0) == code]
    if not found:
        return None
    # Prefer the last non-empty definition because local additions usually appear near NUM_SPECIES.
    return found[-1]


def dex_no_for_macro(macro):
    text = read_text("include/pokedex.h")
    match = re.search(r"^#define\s+NATIONAL_DEX_{}\s+(\d+)\s*$".format(re.escape(macro)), text, re.M)
    return match.group(1) if match else ""


def _strip_tail_comments(text):
    #-------------------------------------------------------------------------------
    # 末尾の空行と//コメント行を除去する処理（Special Form Entries 対策）
    #-------------------------------------------------------------------------------
    if not text:
        return text
    lines = text.split('\n')
    while lines and (not lines[-1].strip() or lines[-1].lstrip().startswith('//')):
        lines.pop()
    return '\n'.join(lines).strip()


def string_entry(rel_path, org_name):
    text = read_text(rel_path)
    match = re.search(r"^#org @{}\s*\n(.*?)(?=^#org @|\Z)".format(re.escape(org_name)), text, re.M | re.S)
    if not match:
        return ""
    return _strip_tail_comments(match.group(1).strip())


def find_existing_sprite_file(rel_dir, pattern):
    folder = ROOT / rel_dir
    matches = list(folder.glob(pattern))
    return str(matches[0]) if matches else ""


def extract_base_stats(macro):
    text = read_text("src/Base_Stats.c")
    match = re.search(r"\[SPECIES_{}\]\s*=\s*\{{(.*?)\n\t\}},".format(re.escape(macro)), text, re.S)
    if not match:
        return {}
    block = match.group(1)
    fields = {}
    names = {
        "baseHP": "hp",
        "baseAttack": "attack",
        "baseDefense": "defense",
        "baseSpAttack": "sp_attack",
        "baseSpDefense": "sp_defense",
        "baseSpeed": "speed",
        "type1": "type1",
        "type2": "type2",
        "catchRate": "catch_rate",
        "expYield": "exp_yield",
        "evYield_HP": "ev_hp",
        "evYield_Attack": "ev_attack",
        "evYield_Defense": "ev_defense",
        "evYield_SpAttack": "ev_sp_attack",
        "evYield_SpDefense": "ev_sp_defense",
        "evYield_Speed": "ev_speed",
        "item1": "item1",
        "item2": "item2",
        "genderRatio": "gender_ratio",
        "eggCycles": "egg_cycles",
        "friendship": "friendship",
        "growthRate": "growth_rate",
        "eggGroup1": "egg_group1",
        "eggGroup2": "egg_group2",
        "ability1": "ability1",
        "ability2": "ability2",
        "safariZoneFleeRate": "safari_flee",
        "hiddenAbility": "hidden_ability",
        "noFlip": "no_flip",
    }
    for c_name, key in names.items():
        m = re.search(r"\.{}\s*=\s*([^,\n]+)".format(c_name), block)
        if not m:
            continue
        value = m.group(1).strip()
        prefix = COMBO_PREFIXES.get(key)
        fields[key] = strip_prefix(value, prefix) if prefix else value
    return fields


def extract_sprite_info(macro):
    text = read_text("src/Front_Pic_Table.c")
    match = re.search(r"\[SPECIES_{}\]\s*=\s*\{{gFrontSprite(\d+)([A-Za-z0-9_]+)Tiles".format(re.escape(macro)), text)
    if match:
        return match.group(1), match.group(2)
    return "", ""


def extract_pokedex_data(macro):
    text = read_text("src/Pokedex_Data_Table.c")
    dex_no = dex_no_for_macro(macro)
    block = ""
    if dex_no:
        match = re.search(r"\[NATIONAL_DEX_{}\]\s*=\s*\{{(.*?)\n\t\}},".format(re.escape(macro)), text, re.S)
        block = match.group(1) if match else ""
    out = {}
    category = re.search(r"\.categoryName\s*=\s*(\{[^}]*\})", block)
    if category:
        cat_val = category.group(1).strip()
        # 表示用に外側の{}を除去する（保存時に自動付与）
        if cat_val.startswith("{") and cat_val.endswith("}"):
            cat_val = cat_val[1:-1]
        out["category"] = cat_val
    for c_name, key in [("height", "height"), ("weight", "weight")]:
        match = re.search(r"\.{}\s*=\s*([^,\n]+)".format(c_name), block)
        if match:
            out[key] = match.group(1).strip()
    return out


def load_species(code):
    macro = species_by_code(code)
    if not macro:
        return None
    sprite_no, sprite_name = extract_sprite_info(macro)
    data = {
        "macro": macro,
        "species_code": str(code),
        "dex_no": dex_no_for_macro(macro),
        "sprite_no": sprite_no,
        "sprite_name": sprite_name,
        "jp_name": string_entry("strings/Pokemon_Name_Table.string", "NAME_{}".format(macro)),
        "dex_text": string_entry("strings/Pokedex_Data.string", "DEX_ENTRY_{}".format(macro)),
        "front_png": find_existing_sprite_file("graphics/frontspr", "gFrontSprite{}{}.*".format(sprite_no, sprite_name)) if sprite_no and sprite_name else "",
        "back_png": find_existing_sprite_file("graphics/backspr", "gBackShinySprite{}{}.*".format(sprite_no, sprite_name)) if sprite_no and sprite_name else "",
        "icon_png": find_existing_sprite_file("graphics/pokeicon", "gIconSprite{}{}.*".format(sprite_no, sprite_name)) if sprite_no and sprite_name else "",
    }
    data.update(extract_base_stats(macro))
    data.update(extract_pokedex_data(macro))
    return data


def replace_or_insert_define(rel, prefix, macro, value, insert_pattern, final_replace=None):
    text = read_text(rel)
    line = "#define {}{} {}\n".format(prefix, macro, value)
    pattern = r"^#define\s+{}{}\s+.*$".format(prefix, re.escape(macro))
    if re.search(pattern, text, re.M):
        text = re.sub(pattern, line.rstrip("\n"), text, count=1, flags=re.M)
    else:
        inserted = False
        numeric_value = None
        try:
            numeric_value = int(value, 0)
        except ValueError:
            pass
        if numeric_value is not None:
            define_pattern = r"^#define\s+{}[A-Z0-9_]+\s+(0x[0-9A-Fa-f]+|\d+)\s*$".format(prefix)
            matches = list(re.finditer(define_pattern, text, re.M))
            for existing in matches:
                existing_value = int(existing.group(1), 0)
                if existing_value > numeric_value:
                    text = text[:existing.start()] + line + text[existing.start():]
                    inserted = True
                    break
        if inserted:
            pass
        else:
            match = re.search(insert_pattern, text, re.M)
            if not match:
                raise ValueError("Insertion point was not found in {}".format(rel))
            text = text[:match.start()] + line + text[match.start():]
    if final_replace:
        text = re.sub(final_replace[0], final_replace[1], text, flags=re.M)
    write_text(rel, text)


def max_define_macro(rel, prefix):
    text = read_text(rel)
    matches = re.findall(r"^#define\s+{}([A-Z0-9_]+)\s+(0x[0-9A-Fa-f]+|\d+)\s*$".format(prefix), text, re.M)
    valid = [(macro, int(value, 0)) for macro, value in matches if macro]
    return max(valid, key=lambda item: item[1])[0]


def upsert_species_h(macro, code):
    replace_or_insert_define(
        "include/species.h",
        "SPECIES_",
        macro,
        "0x{:X}".format(code),
        r"^#define\s+NUM_SPECIES\b.*$",
    )
    max_macro = max_define_macro("include/species.h", "SPECIES_")
    text = read_text("include/species.h")
    text = re.sub(r"^#define\s+NUM_SPECIES\s+\(.+\)\s*$",
                  "#define NUM_SPECIES (SPECIES_{} + 1)".format(max_macro),
                  text, flags=re.M)
    write_text("include/species.h", text)


def upsert_pokedex_h(macro, dex_no):
    replace_or_insert_define(
        "include/pokedex.h",
        "NATIONAL_DEX_",
        macro,
        str(dex_no),
        r"^#define\s+FINAL_DEX_ENTRY\b.*$",
    )
    max_macro = max_define_macro("include/pokedex.h", "NATIONAL_DEX_")
    text = read_text("include/pokedex.h")
    text = re.sub(r"^#define\s+FINAL_DEX_ENTRY\s+NATIONAL_DEX_[A-Z0-9_]+.*$",
                  "#define FINAL_DEX_ENTRY NATIONAL_DEX_{} //The last true National Dex entry.".format(max_macro),
                  text, flags=re.M)
    write_text("include/pokedex.h", text)


def upsert_string(rel_path, org_name, body):
    text = read_text(rel_path)
    entry = "#org @{}\n{}\n".format(org_name, body.strip())
    pattern = r"^#org @{}\s*\n.*?(?=^#org @|\Z)".format(re.escape(org_name))

    # ファイル末尾の//コメント行を保持する（//Special Form Entries など）
    tail_m = re.search(r"(\n(?:[ \t]*//[^\n]*(?:\n|$))+)\s*$", text)
    tail_block = tail_m.group(1).rstrip() if tail_m else ""

    if re.search(pattern, text, re.M | re.S):
        text = re.sub(pattern, entry.rstrip("\n"), text, count=1, flags=re.M | re.S)
    else:
        text = text.rstrip() + "\n\n" + entry

    # 末尾コメントが消えた場合は再付与する
    if tail_block and not text.rstrip().endswith(tail_block.strip()):
        text = text.rstrip() + "\n" + tail_block.strip() + "\n"

    write_text(rel_path, text)


def ensure_sprite_declarations(sprite_no, sprite_name):
    rel = "include/sprite_data.h"
    text = read_text(rel)
    entries = [
        ("gFrontSprite", "Tiles"),
        ("gBackShinySprite", "Tiles"),
        ("gFrontSprite", "Pal"),
        ("gBackShinySprite", "Pal"),
        ("gIconSprite", "Tiles"),
    ]
    for prefix, suffix in entries:
        symbol = "{}{}{}{}".format(prefix, sprite_no, sprite_name, suffix)
        if symbol in text:
            continue
        line = "extern const u8 {}[];".format(symbol)
        pattern = r"^extern const u8 {}[0-9]+[A-Za-z0-9_]+{}\[\];\s*$".format(prefix, suffix)
        matches = list(re.finditer(pattern, text, re.M))
        if not matches:
            raise ValueError("Could not find {}{} section".format(prefix, suffix))
        last = matches[-1]
        text = text[:last.end()] + "\n" + line + text[last.end():]
    write_text(rel, text)


def upsert_line_before_giga(rel, macro, line):
    text = read_text(rel)
    pattern = r"^\s*\[SPECIES_{}\]\s*=.*$".format(re.escape(macro))
    if re.search(pattern, text, re.M):
        text = re.sub(pattern, line.rstrip("\n"), text, count=1, flags=re.M)
    else:
        match = re.search(r"^\s*\[SPECIES_VENUSAUR_GIGA\]\s*=", text, re.M)
        if not match:
            match = re.search(r"^\};", text, re.M)
        if not match:
            raise ValueError("Insertion point was not found in {}".format(rel))
        text = text[:match.start()] + line + text[match.start():]
    write_text(rel, text)


def upsert_pic_tables(data):
    macro, n, s = data["macro"], data["sprite_no"], data["sprite_name"]
    table_lines = {
        "src/Front_Pic_Table.c": "\t[SPECIES_{m}] =            {{gFrontSprite{n}{s}Tiles, (64 * 64) / 2, SPECIES_{m}}},\n",
        "src/Back_Pic_Table.c": "\t[SPECIES_{m}] =            {{gBackShinySprite{n}{s}Tiles, (64 * 64) / 2, SPECIES_{m}}},\n",
        "src/Palette_Table.c": "\t[SPECIES_{m}] =            {{gFrontSprite{n}{s}Pal, SPECIES_{m}, 0x0}},\n",
        "src/Shiny_Palette_Table.c": "\t[SPECIES_{m}] =            {{gBackShinySprite{n}{s}Pal, SPECIES_{m} + NUM_SPECIES, 0x0}},\n",
        "src/Icon_Table.c": "\t[SPECIES_{m}] =            gIconSprite{n}{s}Tiles,\n",
    }
    for rel, template in table_lines.items():
        upsert_line_before_giga(rel, macro, template.format(m=macro, n=n, s=s))


def base_stats_block(data):
    return """
\t[SPECIES_{macro}] =
\t{{
\t\t.baseHP \t\t= {hp},
\t\t.baseAttack \t= {attack},
\t\t.baseDefense \t= {defense},
\t\t.baseSpAttack \t= {sp_attack},
\t\t.baseSpDefense \t= {sp_defense},
\t\t.baseSpeed \t\t= {speed},
\t\t.type1 = TYPE_{type1},
\t\t.type2 = TYPE_{type2},
\t\t.catchRate = {catch_rate},
\t\t.expYield = {exp_yield},
\t\t.evYield_HP \t\t= {ev_hp},
\t\t.evYield_Attack \t= {ev_attack},
\t\t.evYield_Defense \t= {ev_defense},
\t\t.evYield_SpAttack \t= {ev_sp_attack},
\t\t.evYield_SpDefense \t= {ev_sp_defense},
\t\t.evYield_Speed \t\t= {ev_speed},
\t\t.item1 = ITEM_{item1},
\t\t.item2 = ITEM_{item2},
\t\t.genderRatio = {gender_ratio},
\t\t.eggCycles = {egg_cycles},
\t\t.friendship = {friendship},
\t\t.growthRate = GROWTH_{growth_rate},
\t\t.eggGroup1 = EGG_GROUP_{egg_group1},
\t\t.eggGroup2 = EGG_GROUP_{egg_group2},
\t\t.ability1 = ABILITY_{ability1},
\t\t.ability2 = ABILITY_{ability2},
\t\t.safariZoneFleeRate = {safari_flee},
\t\t.hiddenAbility = ABILITY_{hidden_ability},
\t\t.noFlip = {no_flip},
\t}},
""".format(**data)


def upsert_base_stats(data):
    rel = "src/Base_Stats.c"
    text = read_text(rel)
    macro = data["macro"]
    block = base_stats_block(data)
    pattern = r"\n\t\[SPECIES_{}\]\s*=\s*\{{.*?\n\t\}},".format(re.escape(macro))
    if re.search(pattern, text, re.S):
        text = re.sub(pattern, block.rstrip("\n"), text, count=1, flags=re.S)
    else:
        text = text.replace("\n};", block + "};", 1)
    write_text(rel, text)


def pokedex_block(data):
    return """
\t[NATIONAL_DEX_{macro}] =
\t{{
\t\t.categoryName = {category},
\t\t.height = {height},
\t\t.weight = {weight},
\t\t.description = DEX_ENTRY_{macro},
\t\t.pokemonScale = 0,
\t\t.pokemonOffset = 0,
\t\t.trainerScale = 0,
\t\t.trainerOffset = 0,
\t}},
""".format(**data)


def upsert_pokedex_tables(data):
    macro = data["macro"]
    rel = "src/Pokedex_Data_Table.c"
    text = read_text(rel)
    block = pokedex_block(data)
    pattern = r"\n\t\[NATIONAL_DEX_{}\]\s*=\s*\{{.*?\n\t\}},".format(re.escape(macro))
    if re.search(pattern, text, re.S):
        text = re.sub(pattern, block.rstrip("\n"), text, count=1, flags=re.S)
    else:
        text = text.replace("\n};\n\n//Certain Pokemon forms", block + "};\n\n//Certain Pokemon forms", 1)
    write_text(rel, text)

    rel = "src/Species_To_Pokdex_Table.c"
    text = read_text(rel)
    line = "\t[SPECIES_{} - 1] = NATIONAL_DEX_{},\n".format(macro, macro)
    pattern = r"^\s*\[SPECIES_{}\s*-\s*1\]\s*=.*$".format(re.escape(macro))
    if re.search(pattern, text, re.M):
        text = re.sub(pattern, line.rstrip("\n"), text, count=1, flags=re.M)
    else:
        text = text.replace("\n};", "\n" + line + "};", 1)
    write_text(rel, text)


def copy_sprite(source, rel_dir, filename):
    source = source.strip()
    if not source:
        return
    src = Path(source)
    if not src.exists():
        raise ValueError("Sprite file was not found: {}".format(source))
    dst = ROOT / rel_dir / filename
    if src.resolve() != dst.resolve():
        shutil.copy2(str(src), str(dst))


def save_species(data):
    backup = make_backup(TEXT_FILES)
    try:
        copy_sprite(data["front_png"], "graphics/frontspr", "gFrontSprite{}{}.png".format(data["sprite_no"], data["sprite_name"]))
        copy_sprite(data["back_png"], "graphics/backspr", "gBackShinySprite{}{}.png".format(data["sprite_no"], data["sprite_name"]))
        copy_sprite(data["icon_png"], "graphics/pokeicon", "gIconSprite{}{}.png".format(data["sprite_no"], data["sprite_name"]))
        upsert_species_h(data["macro"], data["species_code"])
        upsert_pokedex_h(data["macro"], data["dex_no"])
        ensure_sprite_declarations(data["sprite_no"], data["sprite_name"])
        upsert_pic_tables(data)
        upsert_base_stats(data)
        upsert_pokedex_tables(data)
        upsert_string("strings/Pokemon_Name_Table.string", "NAME_{}".format(data["macro"]), data["jp_name"])
        upsert_string("strings/Pokedex_Data.string", "DEX_ENTRY_{}".format(data["macro"]), data["dex_text"])
    except Exception:
        restore_backup(backup)
        raise
    return backup


class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("INUNU One Editor - ポケモン編集ツール")
        self.geometry("900x820")
        self.resizable(False, True)
        if APP_ICON.exists():
            try:
                self.iconbitmap(str(APP_ICON))
            except Exception:
                pass
        self.vars = {}
        self.widgets = {}
        self.placeholder_active = set()
        self.dex_placeholder_active = False
        self.current_macro = None
        self.loading = False
        self.code_reload_after_id = None
        self.combo_values = {
            "type1":        [to_japanese("type1",        v) for v in find_constants("TYPE_")],
            "type2":        [to_japanese("type2",        v) for v in find_constants("TYPE_")],
            "item1":        [to_japanese("item1",        v) for v in find_constants("ITEM_")],
            "item2":        [to_japanese("item2",        v) for v in find_constants("ITEM_")],
            "growth_rate":  [to_japanese("growth_rate",  v) for v in find_constants("GROWTH_")],
            "egg_group1":   [to_japanese("egg_group1",   v) for v in find_constants("EGG_GROUP_")],
            "egg_group2":   [to_japanese("egg_group2",   v) for v in find_constants("EGG_GROUP_")],
            "ability1":     [to_japanese("ability1",     v) for v in find_constants("ABILITY_")],
            "ability2":     [to_japanese("ability2",     v) for v in find_constants("ABILITY_")],
            "hidden_ability":[to_japanese("hidden_ability", v) for v in find_constants("ABILITY_")],
            "gender_ratio": [to_japanese("gender_ratio", v) for v in [
                "PERCENT_FEMALE(50)", "PERCENT_FEMALE(12.5)", "PERCENT_FEMALE(25)",
                "PERCENT_FEMALE(75)", "PERCENT_FEMALE(100)", "PERCENT_FEMALE(0)",
                "MON_GENDERLESS"]],
            "no_flip":      [to_japanese("no_flip",      v) for v in ["FALSE", "TRUE"]],
        }
        self.create_widgets()
        self.load_next_blank()

    def field(self, parent, key, label, row, col, width=18, combo=False):
        ttk.Label(parent, text=label).grid(row=row, column=col, sticky="w", padx=6, pady=3)
        var = tk.StringVar()
        self.vars[key] = var
        if combo:
            ent = ttk.Combobox(parent, textvariable=var, width=width, values=self.combo_values.get(key, []))
        else:
            ent = tk.Entry(parent, textvariable=var, width=width)
            self.bind_placeholder(key, ent)
        ent.grid(row=row, column=col + 1, sticky="we", padx=6, pady=3)
        self.widgets[key] = ent
        return ent

    def spin_field(self, parent, key, label, row, col, width=14):
        ttk.Label(parent, text=label).grid(row=row, column=col, sticky="w", padx=6, pady=3)
        var = tk.StringVar()
        self.vars[key] = var
        spin = ttk.Spinbox(parent, textvariable=var, width=width, from_=0, to=0xFFFF, increment=1, command=self.schedule_code_reload)
        spin.grid(row=row, column=col + 1, sticky="we", padx=6, pady=3)
        self.widgets[key] = spin
        spin.bind("<KeyRelease>", lambda _event: self.schedule_code_reload())
        spin.bind("<FocusOut>", lambda _event: self.schedule_code_reload(0))
        return spin

    def file_field(self, parent, key, label, row):
        ttk.Label(parent, text=label).grid(row=row, column=0, sticky="w", padx=6, pady=3)
        var = tk.StringVar()
        self.vars[key] = var
        ent = tk.Entry(parent, textvariable=var, width=82)
        ent.grid(row=row, column=1, sticky="we", padx=6, pady=3)
        self.widgets[key] = ent
        self.bind_placeholder(key, ent)
        ttk.Button(parent, text="参照", command=lambda: self.browse_png(key)).grid(row=row, column=2, padx=3, pady=3)
        ttk.Button(parent, text="表示", command=lambda: self.show_png(key)).grid(row=row, column=3, padx=3, pady=3)

    def bind_placeholder(self, key, widget):
        widget.bind("<FocusIn>", lambda _event, k=key: self.clear_placeholder(k))
        widget.bind("<FocusOut>", lambda _event, k=key: self.apply_placeholder(k))

    def clear_placeholder(self, key):
        if key in self.placeholder_active:
            self.vars[key].set("")
            widget = self.widgets.get(key)
            if widget is not None:
                widget.config(fg="black")
            self.placeholder_active.discard(key)

    def apply_placeholder(self, key):
        if key not in PLACEHOLDERS:
            return
        if self.vars[key].get().strip() != "":
            return
        self.vars[key].set(PLACEHOLDERS[key])
        widget = self.widgets.get(key)
        if widget is not None:
            widget.config(fg="#8a8f98")
        self.placeholder_active.add(key)

    def apply_all_placeholders(self):
        for key in PLACEHOLDERS:
            if key in self.vars:
                self.apply_placeholder(key)
        self.apply_dex_placeholder()

    def set_field(self, key, value):
        if key in self.placeholder_active:
            self.placeholder_active.discard(key)
            widget = self.widgets.get(key)
            if widget is not None:
                widget.config(fg="black")
        self.vars[key].set(str(value))

    def browse_png(self, key):
        #-------------------------------------------------------------------------------
        # PNG参照ダイアログ：選択したファイルをgraphicsフォルダへ自動リネーム＆コピーする処理
        #-------------------------------------------------------------------------------
        sprite_no = self.vars.get("sprite_no", tk.StringVar()).get().strip()
        sprite_name = self.vars.get("sprite_name", tk.StringVar()).get().strip()
        if key in ("front_png", "back_png", "icon_png") and (not sprite_no or not sprite_name):
            messagebox.showerror("エラー", "画像番号と画像名サフィックスを先に入力してください")
            return

        path = filedialog.askopenfilename(title="PNGを選択", filetypes=[("PNG files", "*.png"), ("All files", "*.*")])
        if not path:
            return

        if key == "front_png":
            rel_dir = "graphics/frontspr"
            filename = "gFrontSprite{}{}.png".format(sprite_no, sprite_name)
        elif key == "back_png":
            rel_dir = "graphics/backspr"
            filename = "gBackShinySprite{}{}.png".format(sprite_no, sprite_name)
        elif key == "icon_png":
            rel_dir = "graphics/pokeicon"
            filename = "gIconSprite{}{}.png".format(sprite_no, sprite_name)
        else:
            self.vars[key].set(path)
            return

        src = Path(path)
        dst = ROOT / rel_dir / filename
        if src.resolve() != dst.resolve():
            try:
                shutil.copy2(str(src), str(dst))
            except Exception as exc:
                messagebox.showerror("コピーエラー", str(exc))
                return

        self.vars[key].set(str(dst))

    def show_png(self, key):
        path = self.get_field(key)
        if not path:
            messagebox.showinfo("画像表示", "画像パスが空です")
            return
        image_path = Path(path)
        if not image_path.exists():
            messagebox.showerror("画像表示", "画像が見つかりません:\n{}".format(path))
            return
        try:
            img = tk.PhotoImage(file=str(image_path))
        except Exception as exc:
            messagebox.showerror("画像表示", "画像を表示できません:\n{}".format(exc))
            return
        win = tk.Toplevel(self)
        win.title(image_path.name)
        label = ttk.Label(win, image=img)
        label.image = img
        label.pack(padx=12, pady=12)

    def show_all_pngs(self):
        items = [
            ("frontspr", self.get_field("front_png")),
            ("backspr", self.get_field("back_png")),
            ("pokeicon", self.get_field("icon_png")),
        ]
        win = tk.Toplevel(self)
        win.title("PNG画像まとめ表示")
        images = []
        any_image = False
        for col, (label_text, path) in enumerate(items):
            frame = ttk.Frame(win, padding=10)
            frame.grid(row=0, column=col, sticky="n")
            ttk.Label(frame, text=label_text).pack(anchor="center", pady=(0, 6))
            if not path:
                ttk.Label(frame, text="未指定").pack()
                continue
            image_path = Path(path)
            if not image_path.exists():
                ttk.Label(frame, text="見つかりません").pack()
                ttk.Label(frame, text=path, wraplength=220).pack()
                continue
            try:
                img = tk.PhotoImage(file=str(image_path))
            except Exception as exc:
                ttk.Label(frame, text="表示できません").pack()
                ttk.Label(frame, text=str(exc), wraplength=220).pack()
                continue
            images.append(img)
            ttk.Label(frame, image=img).pack()
            ttk.Label(frame, text=image_path.name, wraplength=220).pack(pady=(6, 0))
            any_image = True
        win.images = images
        if not any_image:
            ttk.Label(win, text="表示できるPNGがありません").grid(row=1, column=0, columnspan=3, padx=12, pady=12)

    def create_widgets(self):
        root = ttk.Frame(self, padding=12)
        root.pack(fill="both", expand=True)

        basic = ttk.LabelFrame(root, text="基本情報")
        basic.pack(fill="x", pady=5)
        self.field(basic, "macro", "SPECIES_名", 0, 0, 30)
        self.spin_field(basic, "species_code", "ポケモンコード", 0, 2, 14)
        self.field(basic, "sprite_name", "画像名サフィックス", 1, 0, 30)
        self.field(basic, "sprite_no", "画像番号", 1, 2, 14)
        self.field(basic, "jp_name", "表示名", 2, 0, 30)
        self.field(basic, "dex_no", "全国図鑑番号", 2, 2, 14)
        self.field(basic, "category", "分類 bytes", 3, 0, 54)
        self.field(basic, "height", "高さ", 3, 2, 14)
        self.field(basic, "weight", "重さ", 4, 2, 14)
        ttk.Button(basic, text="コード読込", command=self.load_by_code).grid(row=4, column=0, padx=6, pady=4, sticky="w")
        ttk.Button(basic, text="次の空き番号", command=self.load_next_blank).grid(row=4, column=1, padx=6, pady=4, sticky="w")
        self.status = ttk.Label(basic, text="")
        self.status.grid(row=4, column=2, columnspan=2, sticky="w", padx=6)

        stats = ttk.LabelFrame(root, text="種族値・基本設定")
        stats.pack(fill="x", pady=5)
        keys = [
            ("hp", "HP", False), ("attack", "攻撃", False), ("defense", "防御", False),
            ("sp_attack", "特攻", False), ("sp_defense", "特防", False), ("speed", "素早さ", False),
            ("type1", "タイプ1", True), ("type2", "タイプ2", True), ("catch_rate", "捕獲率", False),
            ("exp_yield", "経験値", False), ("gender_ratio", "性別", True), ("egg_cycles", "孵化歩数", False),
            ("friendship", "なつき", False), ("growth_rate", "成長", True), ("egg_group1", "タマゴ1", True),
            ("egg_group2", "タマゴ2", True), ("ability1", "特性1", True), ("ability2", "特性2", True),
            ("hidden_ability", "隠れ特性", True), ("item1", "道具1", True), ("item2", "道具2", True),
            ("no_flip", "noFlip", True), ("safari_flee", "サファリ", False),
        ]
        for i, (key, label, combo) in enumerate(keys):
            self.field(stats, key, label, i // 3, (i % 3) * 2, 17, combo)

        evs = ttk.LabelFrame(root, text="努力値")
        evs.pack(fill="x", pady=5)
        for i, (key, label) in enumerate([
            ("ev_hp", "HP"), ("ev_attack", "攻撃"), ("ev_defense", "防御"),
            ("ev_sp_attack", "特攻"), ("ev_sp_defense", "特防"), ("ev_speed", "素早さ"),
        ]):
            self.field(evs, key, label, i // 3, (i % 3) * 2, 12)

        sprites = ttk.LabelFrame(root, text="PNG画像")
        sprites.pack(fill="x", pady=5)
        self.file_field(sprites, "front_png", "frontspr PNG", 0)
        self.file_field(sprites, "back_png", "backspr PNG", 1)
        self.file_field(sprites, "icon_png", "pokeicon PNG", 2)
        ttk.Button(sprites, text="3画像をまとめて表示", command=self.show_all_pngs).grid(row=3, column=1, sticky="w", padx=6, pady=5)

        dex = ttk.LabelFrame(root, text="図鑑説明文")
        dex.pack(fill="both", expand=True, pady=5)
        self.dex_text = tk.Text(dex, width=104, height=6)
        self.dex_text.pack(fill="both", expand=True, padx=6, pady=6)
        self.dex_text.bind("<FocusIn>", lambda _event: self.clear_dex_placeholder())
        self.dex_text.bind("<FocusOut>", lambda _event: self.apply_dex_placeholder())

        buttons = ttk.Frame(root)
        buttons.pack(fill="x", pady=8)
        ttk.Button(buttons, text="表示中コードを再読込", command=self.load_by_code).pack(side="left", padx=4)
        ttk.Button(buttons, text="表示中IDを保存", command=self.run_save).pack(side="right", padx=4)
        ttk.Button(buttons, text="一括保存", command=self.run_save).pack(side="right", padx=4)

    def set_code_value(self, code):
        self.vars["species_code"].set(str(code))

    def get_field(self, key):
        if key in self.placeholder_active:
            return ""
        return self.vars[key].get().strip()

    def clear_dex_placeholder(self):
        if self.dex_placeholder_active:
            self.dex_text.delete("1.0", "end")
            self.dex_text.config(fg="black")
            self.dex_placeholder_active = False

    def apply_dex_placeholder(self):
        if self.dex_text.get("1.0", "end").strip():
            return
        self.dex_text.insert("1.0", DEX_TEXT_PLACEHOLDER)
        self.dex_text.config(fg="#8a8f98")
        self.dex_placeholder_active = True

    def set_dex_text(self, value):
        self.clear_dex_placeholder()
        self.dex_text.delete("1.0", "end")
        if value:
            self.dex_text.insert("1.0", value)
            self.dex_text.config(fg="black")
            self.dex_placeholder_active = False
        else:
            self.apply_dex_placeholder()

    def get_dex_text(self):
        if self.dex_placeholder_active:
            return ""
        return self.dex_text.get("1.0", "end").strip()

    def clear_fields(self, keep_code=True):
        code = self.vars["species_code"].get()
        for var in self.vars.values():
            var.set("")
        for key in list(self.placeholder_active):
            widget = self.widgets.get(key)
            if widget is not None:
                widget.config(fg="black")
        self.placeholder_active.clear()
        if keep_code:
            self.vars["species_code"].set(code)
        self.dex_text.delete("1.0", "end")
        self.dex_text.config(fg="black")
        self.dex_placeholder_active = False
        self.current_macro = None

    def load_next_blank(self):
        state = parse_state()
        self.clear_fields(False)
        self.set_code_value(state["next_species_code"])
        self.vars["sprite_no"].set(str(state["next_sprite_no"]))
        self.vars["dex_no"].set(str(state["next_dex_no"]))
        self.status.config(text="未登録コードです。必要項目を入力して保存してください。")
        self.apply_all_placeholders()

    def schedule_code_reload(self, delay=250):
        if self.loading:
            return
        if self.code_reload_after_id is not None:
            self.after_cancel(self.code_reload_after_id)
        self.code_reload_after_id = self.after(delay, self.load_by_code)

    def load_by_code(self):
        self.code_reload_after_id = None
        try:
            code = code_to_int(self.vars["species_code"].get())
        except Exception:
            messagebox.showerror("エラー", "ポケモンコードは10進数で入力してください")
            return
        self.loading = True
        data = load_species(code)
        self.clear_fields(True)
        self.set_code_value(code)
        if not data:
            self.status.config(text="未登録コードです。空欄で表示しています。")
            self.apply_all_placeholders()
            self.loading = False
            return
        self.current_macro = data.get("macro")
        for key, value in data.items():
            if key == "dex_text":
                self.set_dex_text(value)
            elif key == "species_code":
                continue
            elif key in self.vars:
                self.set_field(key, to_japanese(key, value))
        self.status.config(text="読み込み済み: SPECIES_{}".format(self.current_macro))
        self.apply_all_placeholders()
        self.loading = False

    def collect(self):
        data = {key: self.get_field(key) for key in self.vars}
        macro = data["macro"].upper().replace("SPECIES_", "").strip()
        if not re.match(r"^[A-Z0-9_]+$", macro):
            raise ValueError("SPECIES_名は英大文字・数字・アンダースコアで入力してください")
        data["macro"] = macro
        if not data["sprite_name"]:
            data["sprite_name"] = pascal_from_macro(macro)
        if not re.match(r"^[A-Za-z0-9_]+$", data["sprite_name"]):
            raise ValueError("画像名サフィックスは英数字で入力してください")
        # 分類フィールド: かな表記をコードに変換して{}で囲む
        cat = data.get("category", "").strip()
        if cat:
            cat_code = from_japanese("category", cat)
            data["category"] = "{" + cat_code + "}"
        required_text = ["jp_name", "category", "gender_ratio", "type1", "type2", "growth_rate", "egg_group1", "egg_group2", "ability1", "ability2", "hidden_ability", "item1", "item2", "no_flip"]
        for key in required_text:
            if not data[key]:
                raise ValueError("{} を入力してください".format(key))
        for key in COMBO_PREFIXES:
            data[key] = strip_prefix(from_japanese(key, data[key]).upper(), COMBO_PREFIXES[key])
        data["gender_ratio"] = from_japanese("gender_ratio", data["gender_ratio"])
        data["no_flip"] = from_japanese("no_flip", data["no_flip"]).upper()
        data["species_code"] = code_to_int(data["species_code"])
        data["dex_no"] = int(data["dex_no"], 10)
        data["sprite_no"] = int(data["sprite_no"], 10)
        for key in ["hp", "attack", "defense", "sp_attack", "sp_defense", "speed",
                    "catch_rate", "exp_yield", "ev_hp", "ev_attack", "ev_defense",
                    "ev_sp_attack", "ev_sp_defense", "ev_speed", "egg_cycles",
                    "friendship", "safari_flee", "height", "weight"]:
            if data[key] == "":
                raise ValueError("{} を入力してください".format(key))
            data[key] = int(data[key], 10)
        data["dex_text"] = self.get_dex_text()
        if not data["dex_text"]:
            raise ValueError("図鑑説明文を入力してください")
        return data

    def run_save(self):
        try:
            data = self.collect()
            backup = save_species(data)
            self.status.config(text="保存済み: SPECIES_{}".format(data["macro"]))
            messagebox.showinfo("完了", "一括保存しました。\nバックアップ: {}".format(backup))
        except Exception as exc:
            messagebox.showerror("エラー", str(exc))


if __name__ == "__main__":
    App().mainloop()
