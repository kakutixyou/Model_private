"""Validation and pure event helpers for to.unity.content.v1."""
from __future__ import annotations

import copy
import json
import random
from pathlib import Path
from typing import Any, Iterable

SCHEMA = "to.unity.content.v1"
TRIGGERS = frozenset({"interact", "enter_area", "use_item", "use_skill", "defeat_enemy", "quest_condition", "walk_steps", "manual"})
ACTIONS = frozenset({"add_party_character", "remove_party_character", "damage_area", "grant_item", "set_flag", "teleport", "play_dialogue", "enter_ending", "force_battle", "random_battle"})
CONDITIONS = frozenset({"party_has", "party_not_has", "item_count_at_least", "flag_equals", "all", "any"})


class ContentValidationError(ValueError):
    pass


def validate_project(value: Any) -> list[str]:
    errors: list[str] = []
    if not isinstance(value, dict):
        return ["project must be a JSON object"]
    if value.get("schema") != SCHEMA:
        errors.append(f"schema must be {SCHEMA}")
    for section in ("characters", "events"):
        if not isinstance(value.get(section), list):
            errors.append(f"{section} must be a list")

    characters = value.get("characters", [])
    char_ids = set()
    if isinstance(characters, list):
        for index, character in enumerate(characters):
            if not isinstance(character, dict):
                errors.append(f"characters[{index}] must be an object"); continue
            cid = character.get("id")
            if not isinstance(cid, str) or not cid.strip(): errors.append(f"characters[{index}].id is required")
            elif cid in char_ids: errors.append(f"duplicate character id: {cid}")
            else: char_ids.add(cid)
            stats = character.get("stats")
            if stats is not None:
                if not isinstance(stats, dict): errors.append(f"character {cid}: stats must be an object")
                else:
                    for name in ("hp", "mp", "attack", "defense", "speed"):
                        number = stats.get(name)
                        if not isinstance(number, int) or isinstance(number, bool) or number < 0:
                            errors.append(f"character {cid}: stats.{name} must be a non-negative integer")

    events = value.get("events", [])
    event_ids = set()
    if isinstance(events, list):
        for index, event in enumerate(events):
            prefix = f"events[{index}]"
            if not isinstance(event, dict): errors.append(f"{prefix} must be an object"); continue
            eid = event.get("id")
            if not isinstance(eid, str) or not eid.strip(): errors.append(f"{prefix}.id is required")
            elif eid in event_ids: errors.append(f"duplicate event id: {eid}")
            else: event_ids.add(eid)
            trigger = event.get("trigger")
            if trigger not in TRIGGERS: errors.append(f"event {eid}: unsupported trigger {trigger!r}")
            actions = event.get("actions")
            if not isinstance(actions, list) or not actions:
                errors.append(f"event {eid}: actions must be a non-empty list")
                continue
            for action_index, action in enumerate(actions):
                if not isinstance(action, dict): errors.append(f"event {eid}: actions[{action_index}] must be an object"); continue
                kind = action.get("type")
                if kind not in ACTIONS: errors.append(f"event {eid}: unsupported action {kind!r}")
                if kind == "add_party_character":
                    cid = action.get("character_id")
                    if cid not in char_ids: errors.append(f"event {eid}: unknown recruited character {cid!r}")
                if kind in ("force_battle", "random_battle"):
                    battle = action.get("battle")
                    if not isinstance(battle, dict):
                        errors.append(f"event {eid}: battle settings are required")
                    else:
                        enemies = battle.get("enemies")
                        if not isinstance(enemies, list) or not enemies:
                            errors.append(f"event {eid}: battle.enemies must be a non-empty list")
                        else:
                            for enemy in enemies:
                                if not isinstance(enemy, dict) or not str(enemy.get("enemy_id", "")).strip():
                                    errors.append(f"event {eid}: enemy_id is required")
                                weight = enemy.get("weight", 1)
                                if not isinstance(weight, (int, float)) or isinstance(weight, bool) or weight <= 0:
                                    errors.append(f"event {eid}: enemy weight must be positive")
                        interval = battle.get("step_interval", 1)
                        if not isinstance(interval, int) or isinstance(interval, bool) or interval < 1:
                            errors.append(f"event {eid}: battle.step_interval must be at least 1")
                        if not isinstance(battle.get("heal_after_battle", False), bool):
                            errors.append(f"event {eid}: battle.heal_after_battle must be boolean")
                        base = battle.get("base_chance_percent", 0)
                        increase = battle.get("step_increase_percent", 0)
                        if not isinstance(base, (int, float)) or isinstance(base, bool) or not 0 <= base <= 100:
                            errors.append(f"event {eid}: base_chance_percent must be 0..100")
                        if not isinstance(increase, (int, float)) or isinstance(increase, bool) or increase < 0:
                            errors.append(f"event {eid}: step_increase_percent must be non-negative")
    return errors


def load_project(path: str | Path) -> dict[str, Any]:
    value = json.loads(Path(path).read_text(encoding="utf-8"))
    errors = validate_project(value)
    if errors:
        raise ContentValidationError("; ".join(errors))
    return value


def find_event(project: dict[str, Any], event_id: str) -> dict[str, Any]:
    for event in project.get("events", []):
        if event.get("id") == event_id:
            return event
    raise KeyError(f"unknown event id: {event_id}")


def encounter_chance(battle: dict[str, Any], checks: int) -> float:
    base = float(battle.get("base_chance_percent", 0))
    increase = float(battle.get("step_increase_percent", 0))
    return min(100.0, max(0.0, base + max(0, checks) * increase))


def choose_enemy(enemies: Iterable[dict[str, Any]], rng: random.Random | None = None) -> str:
    rng = rng or random.SystemRandom()
    weighted = [(str(enemy["enemy_id"]), float(enemy.get("weight", 1))) for enemy in enemies
                if str(enemy.get("enemy_id", "")).strip() and float(enemy.get("weight", 1)) > 0]
    total = sum(weight for _, weight in weighted)
    if total <= 0:
        raise ValueError("battle has no positive enemy weights")
    roll = rng.random() * total
    for enemy_id, weight in weighted:
        roll -= weight
        if roll <= 0:
            return enemy_id
    return weighted[-1][0]


def clone_project(project: dict[str, Any]) -> dict[str, Any]:
    return copy.deepcopy(project)
