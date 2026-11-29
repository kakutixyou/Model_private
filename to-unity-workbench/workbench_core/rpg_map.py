"""Translate MV/MZ map layout through an explicit tile-ID and event mapping."""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

from . import stages

EVENT_TILES = {
    "TO_START": "S", "TO_EXIT": "G", "TO_ITEM": "*", "TO_CHECKPOINT": "C",
    "TO_HAZARD": "X", "TO_RESIDENT": "V", "TO_GARDEN": "P", "TO_CREATURE": "M",
}


def read_json(path: Path) -> dict:
    if path.stat().st_size > 4_000_000:
        raise ValueError(f"{path.name}: JSONは4MB以下にしてください。")
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(value, dict):
        raise ValueError(f"{path.name}: JSONオブジェクトが必要です。")
    return value


def read_rules(path: Path) -> dict:
    value = read_json(path)
    if value.get("schema") != "to.rpg-map.rules.v1":
        raise ValueError("タイル対応表のschemaに to.rpg-map.rules.v1 を指定してください。")
    rules = value.get("tilesets")
    if not isinstance(rules, dict) or not rules:
        raise ValueError("tilesetsにツクールのタイルセットIDごとの対応表を入れてください。")
    for key, table in rules.items():
        if not re.fullmatch(r"[1-9][0-9]*", key) or not isinstance(table, dict) or not all(
            re.fullmatch(r"[1-9][0-9]*", tile) and symbol in (".", "#") for tile, symbol in table.items()
        ):
            raise ValueError("tilesetsのキーは正のID、タイルの値は . または # を指定してください。")
    return value


def convert_map(path: Path, rules: dict, village: bool) -> tuple[dict, dict]:
    data = read_json(path)
    if not re.fullmatch(r"Map\d{3,}", path.stem, flags=re.IGNORECASE):
        raise ValueError(f"{path.name}: data/Map001.json の形式のファイル名を指定してください。")
    width, height = data.get("width"), data.get("height")
    if type(width) is not int or type(height) is not int or not (3 <= width <= 32 and 3 <= height <= 32):
        raise ValueError(f"{path.name}: マップは縦横3〜32マスにしてください。")
    if data.get("scrollType", 0) != 0:
        raise ValueError(f"{path.name}: 端がループするマップには対応していません。")

    tileset_id = data.get("tilesetId")
    table = rules["tilesets"].get(str(tileset_id))
    if table is None:
        raise ValueError(f"{path.name}: タイルセットID {tileset_id} の対応表がありません。")
    sizes = width * height
    tiles = data.get("data")
    if not isinstance(tiles, list) or len(tiles) != sizes * 6 or any(type(tile) is not int or tile < 0 for tile in tiles):
        raise ValueError(f"{path.name}: 6層のマップデータを確認してください。")

    visual_tiles = tiles[:sizes * 4]
    unknown = Counter(tile for tile in visual_tiles if tile and str(tile) not in table)
    if unknown:
        preview = "、".join(f"{tile} ({count}回)" for tile, count in unknown.most_common(18))
        raise ValueError(f"{path.name}: 対応表にないタイル {preview}")

    grid = [["."] * width for _ in range(height)]
    for index in range(sizes):
        layers = [tiles[index + layer * sizes] for layer in range(4)]
        if not any(layers) or any(table.get(str(tile)) == "#" for tile in layers):
            grid[index // width][index % width] = "#"

    allowed = stages.VILLAGE_TILES if village else stages.TILES
    ignored = []
    imported = []
    used = set()
    entries = data.get("events")
    if not isinstance(entries, list):
        raise ValueError(f"{path.name}: events配列がありません。")
    creature_name = None
    for event in entries:
        if event is None:
            continue
        if not isinstance(event, dict):
            raise ValueError(f"{path.name}: イベント形式が不正です。")
        event_name = event.get("name", "")
        if not isinstance(event_name, str):
            raise ValueError(f"{path.name}: イベント名が不正です。")
        marker, _, label = event_name.partition(":")
        tile = EVENT_TILES.get(marker.strip().upper())
        if tile is None:
            ignored.append(event_name)
            continue
        if tile not in allowed:
            raise ValueError(f"{path.name}: {marker} は暮らしRPG用のイベントです。")
        x, y = event.get("x"), event.get("y")
        if type(x) is not int or type(y) is not int or not (0 <= x < width and 0 <= y < height):
            raise ValueError(f"{path.name}: {event_name} の座標が範囲外です。")
        if (x, y) in used or grid[y][x] == "#":
            raise ValueError(f"{path.name}: {event_name} が壁または他イベントと重複しています。")
        used.add((x, y))
        grid[y][x] = tile
        imported.append({"name": event_name, "x": x, "y": y})
        if tile == "M":
            creature_name = stages.label(label.strip(), f"{path.name} の TO_CREATURE:生き物名")

    stage_id = path.stem.lower()
    stage = {"id": stage_id, "name": data.get("displayName") or path.stem,
             "grid": stages.validate_grid(["".join(row) for row in grid], stage_id, village)}
    if village:
        stage["creature"] = creature_name
    return stage, {"map": path.name, "imported_events": imported, "ignored_event_names": ignored}


def convert(paths: list[Path], rule_path: Path, title: str, village: bool = True) -> tuple[dict, list[dict]]:
    if not 1 <= len(paths) <= 30:
        raise ValueError("変換するマップは1〜30個にしてください。")
    rules = read_rules(rule_path)
    converted = [convert_map(path, rules, village) for path in paths]
    spec = {"schema": "to.unity.stages.v1", "title": title, "stages": [stage for stage, _ in converted]}
    if village:
        spec["mode"] = stages.VILLAGE_ID
        names = dict.fromkeys(stage["creature"] for stage in spec["stages"])
        spec["characters"] = [{"name": name} for name in names]
        spec["mechanics"] = ["畑で育てた実を使うターン制の共鳴勝負", "生き物を仲間にして次の地区に進む"]
    return stages.validate_spec(spec), [diagnostic for _, diagnostic in converted]
