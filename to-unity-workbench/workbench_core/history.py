"""Validation for editable area encounters and talk events."""
from __future__ import annotations

import re
from collections import deque

ID = "history_encounters"
THEMES = {"plaza", "tombs", "battlefield", "cave"}


def text(value: object, name: str, limit: int = 100) -> str:
    if isinstance(value, str) and 1 <= len(value.strip()) <= limit:
        return value.strip()
    raise ValueError(f"{name}は1〜{limit}文字で指定してください。")


def integer(value: object, name: str, minimum: int, maximum: int) -> int:
    if type(value) is int and minimum <= value <= maximum:
        return value
    raise ValueError(f"{name}は{minimum}〜{maximum}の整数で指定してください。")


def area_config(raw: object, grid: list[str], area: str) -> dict:
    if not isinstance(raw, dict) or raw.get("theme") not in sorted(THEMES):
        raise ValueError(f"{area}: history.theme は {' / '.join(sorted(THEMES))} から指定してください。")
    exits = raw.get("exits")
    if (not isinstance(exits, list) or not 1 <= len(exits) <= 3
            or any(not isinstance(exit_id, str) for exit_id in exits)
            or len(set(exits)) != len(exits) or area in exits):
        raise ValueError(f"{area}: 出口には別のエリアIDを重複なしで1〜3個指定してください。")

    occupied = set()
    walkable = {(x, y): tile for y, row in enumerate(grid) for x, tile in enumerate(row) if tile not in "#X"}
    start = next(cell for cell, tile in walkable.items() if tile == "S")
    reached = {start}
    pending = deque([start])
    while pending:
        x, y = pending.popleft()
        for other in ((x+1, y), (x-1, y), (x, y+1), (x, y-1)):
            if other in walkable and other not in reached:
                reached.add(other)
                pending.append(other)

    def cell(value: object, label: str) -> list[int]:
        if not isinstance(value, list) or len(value) != 2 or any(type(i) is not int for i in value):
            raise ValueError(f"{area}: {label}は [列, 行] の整数ペアで指定してください。")
        key = tuple(value)
        if key not in reached or walkable.get(key) != "." or key in occupied:
            raise ValueError(f"{area}: {label}は到達できる空き通路（.）に指定してください。")
        occupied.add(key)
        return value

    entries = raw.get("encounters", [])
    if not isinstance(entries, list) or len(entries) > 12:
        raise ValueError(f"{area}: 敵は12件以下のリストで指定してください。")
    encounters = []
    ids = set()
    for entry in entries:
        key = entry.get("id") if isinstance(entry, dict) else None
        if not isinstance(key, str) or not re.fullmatch(r"[a-z][a-z0-9_]{0,31}", key) or key in ids:
            raise ValueError(f"{area}: 敵IDは重複しない小文字英数字かアンダースコアで指定してください。")
        ids.add(key)
        moves = entry.get("moves")
        if not isinstance(moves, list) or not 1 <= len(moves) <= 12 or any(not isinstance(move, dict) for move in moves):
            raise ValueError(f"{area}/{key}: movesに1〜12件の行動を入れてください。")
        appearance = entry.get("appearance", "person")
        if appearance not in ("person", "mound"):
            raise ValueError(f"{area}/{key}: appearance は person または mound にしてください。")
        encounters.append({
            "id": key, "name": text(entry.get("name"), f"{key} の名前"), "appearance": appearance,
            "cell": cell(entry.get("cell"), key), "hp": integer(entry.get("hp"), f"{key} のHP", 1, 10000),
            "zero_hp_turn": integer(entry.get("zero_hp_turn", 0), f"{key} のHPが0になるターン", 0, 999),
            "moves": [{"damage": integer(move.get("damage"), "ダメージ", 0, 500),
                       "text": text(move.get("text"), "行動の表示文")} for move in moves],
        })

    result = {"theme": raw["theme"], "exits": exits, "encounters": encounters}
    talk = raw.get("talk")
    if talk is not None:
        delay = talk.get("delay_seconds", 1.5) if isinstance(talk, dict) else None
        if not isinstance(talk, dict) or type(delay) not in (int, float) or not 0.3 <= delay <= 10:
            raise ValueError(f"{area}: 会話イベントの待ち時間は0.3〜10秒にしてください。")
        prefab = talk.get("prefab")
        if prefab != "senshindo" and (
            not isinstance(prefab, str) or not prefab.startswith("Assets/") or not prefab.endswith(".prefab")
            or any(part in ("", ".", "..") for part in prefab.split("/"))
            or any(char in prefab for char in '\\:*?<>"|') or any(ord(char) < 32 for char in prefab)
        ):
            raise ValueError(f"{area}: prefabは senshindo または Assets/ から始まるPrefabパスを指定してください。")
        destination = text(talk.get("destination"), "移動先")
        if destination == area:
            raise ValueError(f"{area}: 会話イベントの移動先は別のエリアにしてください。")
        result["talk"] = {
            "name": text(talk.get("name"), "話す人物の名前"), "cell": cell(talk.get("cell"), "話す人物"),
            "message": text(talk.get("message"), "会話文", 240), "prefab": prefab,
            "spawn_name": text(talk.get("spawn_name", "洗心洞"), "配置するオブジェクトの名前"),
            "spawn_cell": cell(talk.get("spawn_cell"), "Prefabの配置先"),
            "destination": destination, "delay_seconds": delay,
        }
    decorations = raw.get("decorations", [])
    if not isinstance(decorations, list) or len(decorations) > 32:
        raise ValueError(f"{area}: 装飾は32件以下のリストで指定してください。")
    result["decorations"] = []
    for item in decorations:
        kind = item.get("kind") if isinstance(item, dict) else None
        if kind not in ("banner", "grave", "stone", "lantern"):
            raise ValueError(f"{area}: 装飾の種類は banner / grave / stone / lantern から指定してください。")
        result["decorations"].append({"kind": kind, "cell": cell(item.get("cell"), "装飾")})
    return result


def validate_links(areas: list[dict]) -> None:
    index = {area["id"]: area["history"] for area in areas}
    reachable = {areas[0]["id"]}
    pending = deque(reachable)
    for area_id, config in index.items():
        destinations = [*config["exits"]]
        if config.get("talk"):
            destinations.append(config["talk"]["destination"])
        if any(destination not in index for destination in destinations):
            raise ValueError(f"{area_id}: 移動先に存在しないエリアIDがあります。")
    while pending:
        config = index[pending.popleft()]
        for destination in config["exits"]:
            if destination not in reachable:
                reachable.add(destination)
                pending.append(destination)
    if reachable != set(index):
        raise ValueError("最初のエリアから出口を使って訪問できないエリアがあります。")
