#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# 作成者: C2H4
# PokeAPI からアイテムの日本語名を取得して item_names_ja.tsv を生成するスクリプト
# 使用方法: DPE_UI_Run.bat の Python コマンドプロンプトから実行
#   python dpe_fetch_item_names.py

import json
import os
import re
import sys
import time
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

TOOL_DIR   = Path(__file__).resolve().parent
APP_DIR    = TOOL_DIR.parent if TOOL_DIR.name == "_tools" else TOOL_DIR
ROOT       = Path(os.environ.get("DPE_PROJECT_ROOT", APP_DIR.parent)).resolve()
OUTPUT_TSV = TOOL_DIR / "item_names_ja.tsv"
ITEMS_H    = ROOT / "include" / "items.h"
POKEAPI    = "https://pokeapi.co/api/v2"

# PokeAPI と DPE で名称が異なるアイテムの手動対応表
MANUAL_MAP = {
    # DPE定数          PokeAPI名
    "ANTIDOTE":        "antidote",
    "BURN_HEAL":       "burn-heal",
    "ICE_HEAL":        "ice-heal",
    "AWAKENING":       "awakening",
    "PARLYZ_HEAL":     "paralyze-heal",
    "FULL_RESTORE":    "full-restore",
    "MAX_POTION":      "max-potion",
    "HYPER_POTION":    "hyper-potion",
    "SUPER_POTION":    "super-potion",
    "FULL_HEAL":       "full-heal",
    "REVIVE":          "revive",
    "MAX_REVIVE":      "max-revive",
    "FRESH_WATER":     "fresh-water",
    "SODA_POP":        "soda-pop",
    "LEMONADE":        "lemonade",
    "MOOMOO_MILK":     "moomoo-milk",
    "ENERGYPOWDER":    "energypowder",
    "ENERGY_ROOT":     "energy-root",
    "HEAL_POWDER":     "heal-powder",
    "REVIVAL_HERB":    "revival-herb",
    "ETHER":           "ether",
    "MAX_ETHER":       "max-ether",
    "ELIXIR":          "elixir",
    "MAX_ELIXIR":      "max-elixir",
    "LAVA_COOKIE":     "lava-cookie",
    "BLUE_FLUTE":      "blue-flute",
    "YELLOW_FLUTE":    "yellow-flute",
    "RED_FLUTE":       "red-flute",
    "BLACK_FLUTE":     "black-flute",
    "WHITE_FLUTE":     "white-flute",
    "BERRY_JUICE":     "berry-juice",
    "SACRED_ASH":      "sacred-ash",
    "SHOAL_SALT":      "shoal-salt",
    "SHOAL_SHELL":     "shoal-shell",
    "RED_SHARD":       "red-shard",
    "BLUE_SHARD":      "blue-shard",
    "YELLOW_SHARD":    "yellow-shard",
    "GREEN_SHARD":     "green-shard",
    "SUPER_REPEL":     "super-repel",
    "MAX_REPEL":       "max-repel",
    "ESCAPE_ROPE":     "escape-rope",
    "REPEL":           "repel",
    "SUN_STONE":       "sun-stone",
    "MOON_STONE":      "moon-stone",
    "FIRE_STONE":      "fire-stone",
    "THUNDER_STONE":   "thunder-stone",
    "WATER_STONE":     "water-stone",
    "LEAF_STONE":      "leaf-stone",
    "TINY_MUSHROOM":   "tiny-mushroom",
    "BIG_MUSHROOM":    "big-mushroom",
    "PEARL":           "pearl",
    "BIG_PEARL":       "big-pearl",
    "STARDUST":        "stardust",
    "STAR_PIECE":      "star-piece",
    "NUGGET":          "nugget",
    "HEART_SCALE":     "heart-scale",
}


#-------------------------------------------------------------------------------
# URLからJSONデータをフェッチする処理（リトライあり）
#-------------------------------------------------------------------------------
def fetch_json(url, retry=3):
    for attempt in range(retry):
        try:
            if _HAS_REQUESTS:
                resp = _session.get(url, timeout=15)
                resp.raise_for_status()
                return resp.json()
            else:
                req = Request(url, headers={"User-Agent": _UA})
                with urlopen(req, timeout=15) as resp:
                    return json.loads(resp.read().decode("utf-8"))
        except Exception as exc:
            if attempt < retry - 1:
                time.sleep(2)
            else:
                raise RuntimeError("フェッチ失敗: {} ({})".format(url, exc))


#-------------------------------------------------------------------------------
# DPE定数名をPokeAPI名に変換する処理（MASTER_BALL → master-ball）
#-------------------------------------------------------------------------------
def dpe_to_api(name):
    return name.lower().replace("_", "-")


#-------------------------------------------------------------------------------
# アイテムデータから日本語名を取得する処理
#-------------------------------------------------------------------------------
def get_jp_name(item_data):
    for entry in item_data.get("names", []):
        lang = entry.get("language", {}).get("name", "")
        if lang in ("ja", "ja-Hrkt"):
            return entry.get("name", "")
    return ""


#-------------------------------------------------------------------------------
# PokeAPIからアイテム日本語名を取得してitem_names_ja.tsvへ保存する処理
#-------------------------------------------------------------------------------
def _exit_with_message(msg):
    """エラーメッセージを表示してEnterキーを待ってから終了する処理"""
    print(msg)
    input("\nEnter キーで閉じます...")
    sys.exit(1)


def main():
    if not ITEMS_H.exists():
        _exit_with_message("ERROR: {} が見つかりません。".format(ITEMS_H))

    # include/items.h からDPEアイテム定数を読み込む（重複除去）
    text = ITEMS_H.read_text(encoding="utf-8")
    raw_items = re.findall(r"^#define\s+ITEM_([A-Z0-9_]+)\s+[\dA-Fx]", text, re.M)
    seen = set()
    dpe_items = []
    for n in raw_items:
        if n and n != "NONE" and n not in seen:
            seen.add(n)
            dpe_items.append(n)
    print("DPE定義アイテム数: {}".format(len(dpe_items)))

    # PokeAPI のアイテム一覧を取得する
    print("PokeAPIからアイテム一覧を取得中...")
    try:
        list_data = fetch_json("{}/item/?limit=9999".format(POKEAPI))
    except RuntimeError as exc:
        _exit_with_message("ERROR: PokeAPIへの接続に失敗しました:\n{}".format(exc))

    api_name_map = {e["name"]: e["url"] for e in list_data.get("results", [])}
    print("PokeAPI登録アイテム数: {}".format(len(api_name_map)))

    results = {"NONE": "なし"}
    matched = 0
    skipped = 0

    total = len(dpe_items)
    for i, dpe_name in enumerate(dpe_items, 1):
        # 手動対応表を優先してPokeAPI名を決定する
        api_name = MANUAL_MAP.get(dpe_name, dpe_to_api(dpe_name))
        url = api_name_map.get(api_name)

        if not url:
            # よくある変換ルールのバリエーションも試す（例: _ を省いた名前）
            alt = dpe_to_api(dpe_name).replace("-", "")
            url = next((v for k, v in api_name_map.items() if k.replace("-", "") == alt), None)

        if not url:
            skipped += 1
            print("  [{:4}/{:4}] {:30} → 未対応 (NeoDark固有の可能性)".format(i, total, dpe_name))
            continue

        try:
            item_data = fetch_json(url)
            jp_name = get_jp_name(item_data)
            if jp_name:
                results[dpe_name] = jp_name
                print("  [{:4}/{:4}] {:30} → {}".format(i, total, dpe_name, jp_name))
                matched += 1
            else:
                skipped += 1
                print("  [{:4}/{:4}] {:30} → 日本語名なし".format(i, total, dpe_name))
        except RuntimeError as exc:
            skipped += 1
            print("  [{:4}/{:4}] {:30} → エラー: {}".format(i, total, dpe_name, exc))

        # API への過負荷を避けるための待機
        time.sleep(0.25)

    # item_names_ja.tsv へ書き込む
    with OUTPUT_TSV.open("w", encoding="utf-8") as f:
        f.write("# アイテム日本語名変換テーブル (PokeAPI より自動生成)\n")
        f.write("# 形式: 英語定数（ITEM_XXX の XXX 部分）<TAB>日本語名\n")
        f.write("# NeoDark 固有アイテムは手動で追記してください\n")
        for dpe_name in ["NONE"] + sorted(k for k in results if k != "NONE"):
            f.write("{}\t{}\n".format(dpe_name, results[dpe_name]))

    print()
    print("完了: {} 件取得 / {} 件未対応".format(matched + 1, skipped))
    print("出力先: {}".format(OUTPUT_TSV))
    input("\nEnter キーで閉じます...")


if __name__ == "__main__":
    main()
