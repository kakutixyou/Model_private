"""Compile a validated tile-map spec into Workbench Unity source files."""
from __future__ import annotations

import json
import re
from collections import deque
from pathlib import Path

from . import history

ID = "stage_adventure"
VILLAGE_ID = "village_creatures"
DEFAULT_SPEC = Path(__file__).resolve().parent.parent / "examples" / "stages.json"
VILLAGE_SPEC = DEFAULT_SPEC.with_name("village.json")
HISTORY_SPEC = DEFAULT_SPEC.with_name("history.json")
TEMPLATE_SPECS = {ID: DEFAULT_SPEC, VILLAGE_ID: VILLAGE_SPEC, history.ID: HISTORY_SPEC}
TILES = set(".#S*CXG")
VILLAGE_TILES = TILES | set("VPM")
RESERVED_FILENAMES = {"con", "prn", "aux", "nul", *(f"{prefix}{i}" for prefix in ("com", "lpt") for i in range(1, 10))}


def label(value: object, name: str) -> str:
    if isinstance(value, str) and value.strip() and len(value.strip()) <= 100:
        return value.strip()
    raise ValueError(f"{name}は1〜100文字で指定してください。")


def validate_grid(raw: object, stage_id: str, village: bool = False, allow_empty_items: bool = False) -> list[str]:
    if not isinstance(raw, list) or not 3 <= len(raw) <= 32:
        raise ValueError(f"{stage_id}: マップは3〜32行にしてください。")
    width = len(raw[0]) if isinstance(raw[0], str) else 0
    if not 3 <= width <= 32 or any(not isinstance(row, str) or len(row) != width or set(row) - (VILLAGE_TILES if village else TILES) for row in raw):
        raise ValueError(f"{stage_id}: 3〜32列の長方形を {' . # S * C X G V P M' if village else ' . # S * C X G'} で書いてください。")
    cells = {(x, z): tile for z, row in enumerate(raw) for x, tile in enumerate(row)}
    items = list(cells.values())
    if items.count("S") != 1 or items.count("G") != 1 or (not allow_empty_items and "*" not in items):
        extra = "" if allow_empty_items else "、収集物 * を1個以上"
        raise ValueError(f"{stage_id}: SとGを1個ずつ{extra}配置してください。")
    if village and any(items.count(token) != 1 for token in "VM"):
        raise ValueError(f"{stage_id}: 住人 V と生き物 M を1個ずつ配置してください。")
    if village and "P" not in items:
        raise ValueError(f"{stage_id}: 畑 P を1個以上配置してください。")
    start = next(pos for pos, tile in cells.items() if tile == "S")
    reached = {start}
    pending = deque([start])
    while pending:
        x, z = pending.popleft()
        for target in ((x + 1, z), (x - 1, z), (x, z + 1), (x, z - 1)):
            if target not in reached and cells.get(target, "#") not in "#X":
                reached.add(target)
                pending.append(target)
    if any(tile in ("*CGVPM" if village else "*CG") and pos not in reached for pos, tile in cells.items()):
        raise ValueError(f"{stage_id}: スタートから到達できない収集物・チェックポイント・ゴールがあります。")
    return raw


def read_spec(path: Path = DEFAULT_SPEC) -> dict:
    if path.stat().st_size > 256_000:
        raise ValueError("ステージJSONは256KB以下にしてください。")
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    return validate_spec(value)


def validate_spec(value: object) -> dict:
    if not isinstance(value, dict) or value.get("schema") != "to.unity.stages.v1":
        raise ValueError("schema に to.unity.stages.v1 を指定してください。")
    mode = value.get("mode")
    if mode not in (None, VILLAGE_ID, history.ID):
        raise ValueError("未対応のステージモードです。")
    village = mode == VILLAGE_ID
    is_history = mode == history.ID
    title = label(value.get("title"), "ゲーム名")
    reading = label(value["title_reading"], "ゲーム名の読み") if value.get("title_reading") else ""
    raw_stages = value.get("stages")
    if not isinstance(raw_stages, list) or not 1 <= len(raw_stages) <= 30:
        raise ValueError("ステージ数は1〜30にしてください。")
    stages = []
    seen = set()
    for stage in raw_stages:
        stage_id = stage.get("id") if isinstance(stage, dict) else None
        if (not isinstance(stage_id, str) or not re.fullmatch(r"[a-z][a-z0-9_]{0,31}", stage_id)
                or stage_id in seen or stage_id in RESERVED_FILENAMES):
            raise ValueError("ステージIDは重複しない小文字英数字・アンダースコアで指定してください。")
        seen.add(stage_id)
        stages.append({"id": stage_id, "name": label(stage.get("name"), stage_id),
                       "grid": validate_grid(stage.get("grid"), stage_id, village, is_history)})
        if village:
            stages[-1]["creature"] = label(stage.get("creature"), f"{stage_id}の生き物の名前")
        if is_history:
            stages[-1]["history"] = history.area_config(stage.get("history"), stages[-1]["grid"], stage_id)
    if is_history:
        history.validate_links(stages)
    raw_characters = value.get("characters", [])
    mechanics = value.get("mechanics", [])
    if not isinstance(raw_characters, list) or len(raw_characters) > 30 or not isinstance(mechanics, list) or len(mechanics) > 30:
        raise ValueError("charactersとmechanicsはそれぞれ30件以下の配列にしてください。")
    characters = []
    for item in raw_characters:
        if not isinstance(item, dict):
            raise ValueError("キャラクターには name と任意の reading を指定してください。")
        characters.append({"name": label(item.get("name"), "キャラ名"),
                           "reading": label(item["reading"], "読み") if item.get("reading") else ""})
    result = {"schema": value["schema"], "title": title, "title_reading": reading, "characters": characters,
              "mechanics": [label(item, "ゲームの仕組み") for item in mechanics], "stages": stages}
    if mode:
        result["mode"] = mode
    return result


def make_sources(spec: dict, asset_root: str, namespace: str) -> tuple[dict[str, str], tuple[str, ...]]:
    source_files = {
        "Editor/ToWorkbenchSetup.cs": "ToStageSetup.cs.txt",
        "Scripts/ToStagePlayer.cs": "ToStagePlayer.cs.txt",
    }
    sources = {f"{asset_root}/{path}": (Path(__file__).parent / filename).read_text(encoding="utf-8")
               .replace("__NAMESPACE__", namespace) for path, filename in source_files.items()}
    sources[f"{asset_root}/Data/Stages.json"] = json.dumps(spec, ensure_ascii=False, indent=2)
    sources[f"{asset_root}/Scripts/ToVillageLife.cs"] = (Path(__file__).parent / "ToVillageLife.cs.txt").read_text(
        encoding="utf-8").replace("__NAMESPACE__", namespace)
    paths = ["Prefabs/SamplePlayer.prefab", "Prefabs/Collectible.prefab", "Prefabs/Checkpoint.prefab",
             "Prefabs/Hazard.prefab", "Prefabs/Exit.prefab"]
    paths.extend(f"Materials/{name}.mat" for name in ("Floor", "Wall", "Player", "Collectible", "Checkpoint", "Hazard", "Exit"))
    if spec.get("mode") == VILLAGE_ID:
        for name in ("Resident", "Garden", "WildCreature"):
            paths.extend((f"Prefabs/{name}.prefab", f"Materials/{name}.mat"))
    if spec.get("mode") == history.ID:
        for path in ("Editor/ToWorkbenchSetup.cs", "Scripts/ToStagePlayer.cs"):
            key = f"{asset_root}/{path}"
            sources[key] = "#define TO_HISTORY\n" + sources[key]
        for folder, filename in (("Editor", "ToHistorySetup"), ("Scripts", "ToHistoryAdventure")):
            sources[f"{asset_root}/{folder}/{filename}.cs"] = (Path(__file__).parent / f"{filename}.cs.txt").read_text(
                encoding="utf-8").replace("__NAMESPACE__", namespace)
        for name in ("HistoryOpponent", "HistoryGuide", "HistoryMound", "Senshindo"):
            paths.append(f"Prefabs/{name}.prefab")
        paths.extend(f"Materials/{name}.mat" for name in ("HistoryOpponent", "HistoryGuide", "HistoryMound", "SenshindoRoof", "SenshindoWalls"))
        for stage in spec["stages"]:
            paths.extend(f"Materials/{stage['id']}_{suffix}.mat" for suffix in ("ground", "walls"))
    paths.extend(f"Stages/{stage['id']}.unity" for stage in spec["stages"])
    return sources, tuple(f"{asset_root}/Demo/{path}" for path in paths)
