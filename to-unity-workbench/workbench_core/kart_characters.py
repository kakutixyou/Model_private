"""Validation for editable kart character-select catalogs."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

SCHEMA = "to.unity.kart.characters.v1"
ID_PATTERN = re.compile(r"^[a-z][a-z0-9_]{0,47}$")
RESOURCE_PATH_PATTERN = re.compile(r"^[A-Za-z0-9_/-]+$")
STAT_KEYS = ("max_speed", "acceleration", "handling", "boost")


def _text(value: Any, field: str, *, empty: bool = False) -> str:
    if empty and value in (None, ""):
        return ""
    if not isinstance(value, str) or (not empty and not value.strip()) or len(value) > 500:
        raise ValueError(f"{field} must be a {'possibly empty' if empty else 'non-empty'} string of at most 500 characters")
    return value.strip()


def _resource(value: Any, field: str) -> str:
    if value in (None, ""):
        return ""
    if (not isinstance(value, str) or not RESOURCE_PATH_PATTERN.fullmatch(value)
            or value.startswith("/") or value.endswith("/") or ".." in value.split("/")):
        raise ValueError(f"{field} must be a safe Resources-relative path without extension")
    return value


def validate_character_catalog(value: Any) -> dict[str, Any]:
    if not isinstance(value, dict) or value.get("schema") != SCHEMA:
        raise ValueError(f"schema must be {SCHEMA}")
    raw_characters = value.get("characters")
    if not isinstance(raw_characters, list) or not 1 <= len(raw_characters) <= 100:
        raise ValueError("characters must contain 1 to 100 entries")
    characters, ids = [], set()
    for index, character in enumerate(raw_characters):
        field = f"characters[{index}]"
        if not isinstance(character, dict):
            raise ValueError(f"{field} must be an object")
        cid = character.get("id")
        if not isinstance(cid, str) or not ID_PATTERN.fullmatch(cid):
            raise ValueError(f"{field}.id must be a lowercase ID")
        if cid in ids:
            raise ValueError(f"duplicate character ID: {cid}")
        ids.add(cid)
        stats = character.get("stats")
        if not isinstance(stats, dict):
            raise ValueError(f"{field}.stats must be an object")
        normalized_stats = {}
        for key in STAT_KEYS:
            number = stats.get(key)
            if isinstance(number, bool) or not isinstance(number, (int, float)) or not 0 < number <= 1000:
                raise ValueError(f"{field}.stats.{key} must be greater than 0 and at most 1000")
            normalized_stats[key] = number
        characters.append({
            "id": cid,
            "name": _text(character.get("name"), f"{field}.name"),
            "description": _text(character.get("description", ""), f"{field}.description", empty=True),
            "visual_asset": _resource(character.get("visual_asset", ""), f"{field}.visual_asset"),
            "selection_image": _resource(character.get("selection_image", ""), f"{field}.selection_image"),
            "unlock_reward_id": _text(character.get("unlock_reward_id", ""), f"{field}.unlock_reward_id", empty=True),
            "stats": normalized_stats,
        })
    selected = value.get("default_character_id", characters[0]["id"])
    if selected not in ids:
        raise ValueError("default_character_id must reference a character")
    return {"schema": SCHEMA, "default_character_id": selected, "characters": characters}


def read_character_catalog(path: Path) -> dict[str, Any]:
    if path.stat().st_size > 256_000:
        raise ValueError("character catalog JSON must be 256KB or smaller")
    return validate_character_catalog(json.loads(path.read_text(encoding="utf-8-sig")))
