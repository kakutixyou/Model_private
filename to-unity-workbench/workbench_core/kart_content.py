"""Validation helpers for editable kart-stage, reward, image, and event data."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

SCHEMA = "to.unity.kart.v1"
ID_PATTERN = re.compile(r"^[a-z][a-z0-9_]{0,47}$")
RESOURCE_PATH_PATTERN = re.compile(r"^[A-Za-z0-9_/-]+$")
REWARD_TYPES = {"coins", "item", "kart", "skin"}
EVENT_TRIGGERS = {"stage_clear", "reward_acquired", "stage_selected", "manual"}
ACTION_TYPES = {"grant_reward", "play_ending", "return_to_title", "retry_stage", "next_stage", "unlock_stage"}
DEFAULT_KART = {"max_speed": 28.0, "acceleration": 22.0, "turn_speed": 110.0,
                "drift_turn_multiplier": 1.45, "drift_charge_threshold": 1.0,
                "boost_speed_bonus": 12.0, "boost_duration": 1.5}
DEFAULT_RACE = {"total_laps": 3, "checkpoint_count": 3}
DEFAULT_ITEM_BOX = {"rotate_speed": 90.0, "respawn_delay": 4.0, "grant_boost_duration": 2.0}


def _label(value: Any, field: str, *, optional: bool = False) -> str:
    if optional and value is None:
        return ""
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > 100:
        raise ValueError(f"{field} must be a non-empty string of at most 100 characters")
    return value.strip()


def _id(value: Any, field: str) -> str:
    if not isinstance(value, str) or not ID_PATTERN.fullmatch(value):
        raise ValueError(f"{field} must be a lowercase ID (a-z, 0-9, underscore)")
    return value


def _resource_path(value: Any, field: str, *, optional: bool = True) -> str:
    if optional and value in (None, ""):
        return ""
    if (not isinstance(value, str) or not RESOURCE_PATH_PATTERN.fullmatch(value)
            or value.startswith("/") or ".." in value.split("/") or value.endswith("/")):
        raise ValueError(f"{field} must be a safe Resources-relative path without an extension")
    return value


def _settings(value: Any, defaults: dict[str, float | int], field: str,
              integer_keys: set[str] | None = None) -> dict[str, float | int]:
    if value is None:
        value = {}
    if not isinstance(value, dict):
        raise ValueError(f"{field} must be an object")
    result = {}
    integer_keys = integer_keys or set()
    for key, default in defaults.items():
        number = value.get(key, default)
        if isinstance(number, bool) or not isinstance(number, (int, float)):
            raise ValueError(f"{field}.{key} must be a number")
        if number <= 0 or number > 10000:
            raise ValueError(f"{field}.{key} must be greater than 0 and at most 10000")
        if key in integer_keys and type(number) is not int:
            raise ValueError(f"{field}.{key} must be an integer")
        result[key] = number
    return result


def validate_kart_project(value: Any) -> dict[str, Any]:
    """Normalize kart project data. Events/actions and Resources paths are allow-listed."""
    if not isinstance(value, dict) or value.get("schema") != SCHEMA:
        raise ValueError(f"schema must be {SCHEMA}")
    project = value.get("project")
    if not isinstance(project, dict):
        raise ValueError("project must be an object")
    normalized: dict[str, Any] = {
        "schema": SCHEMA,
        "project": {
            "title": _label(project.get("title"), "project.title"),
            "title_scene": _label(project.get("title_scene", "Title"), "project.title_scene"),
            "stage_select_scene": _label(project.get("stage_select_scene", "StageSelect"), "project.stage_select_scene"),
        },
        "kart": _settings(value.get("kart"), DEFAULT_KART, "kart"),
        "race": _settings(value.get("race"), DEFAULT_RACE, "race", {"total_laps", "checkpoint_count"}),
        "item_box": _settings(value.get("item_box"), DEFAULT_ITEM_BOX, "item_box"),
        "images": {
            "kart": _resource_path(value.get("images", {}).get("kart", ""), "images.kart")
            if isinstance(value.get("images", {}), dict) else "",
            "skin": _resource_path(value.get("images", {}).get("skin", ""), "images.skin")
            if isinstance(value.get("images", {}), dict) else "",
        },
    }

    stages = value.get("stages")
    if not isinstance(stages, list) or not 1 <= len(stages) <= 30:
        raise ValueError("stages must contain 1 to 30 entries")
    normalized_stages, stage_ids = [], set()
    for index, stage in enumerate(stages):
        if not isinstance(stage, dict):
            raise ValueError(f"stages[{index}] must be an object")
        sid = _id(stage.get("id"), f"stages[{index}].id")
        if sid in stage_ids:
            raise ValueError(f"duplicate stage ID: {sid}")
        stage_ids.add(sid)
        rewards = stage.get("clear_reward_ids", [])
        if not isinstance(rewards, list) or any(not isinstance(item, str) for item in rewards):
            raise ValueError(f"stages[{index}].clear_reward_ids must be an array of reward IDs")
        clear_event_id = stage.get("clear_event_id", "")
        normalized_stages.append({
            "id": sid,
            "name": _label(stage.get("name"), f"stages[{index}].name"),
            "scene_id": _label(stage.get("scene_id"), f"stages[{index}].scene_id"),
            "thumbnail": _resource_path(stage.get("thumbnail"), f"stages[{index}].thumbnail"),
            "clear_reward_ids": [_id(item, f"stages[{index}].clear_reward_ids") for item in rewards],
            "clear_event_id": _id(clear_event_id, f"stages[{index}].clear_event_id") if clear_event_id else "",
        })
    normalized["stages"] = normalized_stages

    rewards = value.get("rewards", [])
    if not isinstance(rewards, list) or len(rewards) > 200:
        raise ValueError("rewards must be an array with at most 200 entries")
    normalized_rewards, reward_ids = [], set()
    for index, reward in enumerate(rewards):
        if not isinstance(reward, dict):
            raise ValueError(f"rewards[{index}] must be an object")
        rid = _id(reward.get("id"), f"rewards[{index}].id")
        if rid in reward_ids:
            raise ValueError(f"duplicate reward ID: {rid}")
        reward_ids.add(rid)
        kind = reward.get("type")
        if kind not in REWARD_TYPES:
            raise ValueError(f"rewards[{index}].type must be one of {sorted(REWARD_TYPES)}")
        amount = reward.get("amount", 0)
        if type(amount) is not int or amount < 0:
            raise ValueError(f"rewards[{index}].amount must be a non-negative integer")
        normalized_rewards.append({"id": rid, "type": kind,
                                   "name": _label(reward.get("name"), f"rewards[{index}].name"),
                                   "amount": amount,
                                   "image": _resource_path(reward.get("image"), f"rewards[{index}].image")})
    normalized["rewards"] = normalized_rewards

    events = value.get("events", [])
    if not isinstance(events, list) or len(events) > 500:
        raise ValueError("events must be an array with at most 500 entries")
    normalized_events, event_ids = [], set()
    for index, event in enumerate(events):
        if not isinstance(event, dict):
            raise ValueError(f"events[{index}] must be an object")
        eid = _id(event.get("id"), f"events[{index}].id")
        if eid in event_ids:
            raise ValueError(f"duplicate event ID: {eid}")
        event_ids.add(eid)
        trigger = event.get("trigger")
        if trigger not in EVENT_TRIGGERS:
            raise ValueError(f"events[{index}].trigger must be one of {sorted(EVENT_TRIGGERS)}")
        actions = event.get("actions", [])
        if not isinstance(actions, list) or not actions:
            raise ValueError(f"events[{index}].actions must be a non-empty array")
        normalized_actions = []
        for action_index, action in enumerate(actions):
            field = f"events[{index}].actions[{action_index}]"
            if not isinstance(action, dict) or action.get("type") not in ACTION_TYPES:
                raise ValueError(f"{field}.type is unsupported")
            action_type = action["type"]
            item = {"type": action_type}
            if action_type == "grant_reward":
                item["reward_id"] = _id(action.get("reward_id"), f"{field}.reward_id")
            elif action_type in {"play_ending", "unlock_stage"}:
                item["target_id"] = _id(action.get("target_id"), f"{field}.target_id")
            elif action_type in {"retry_stage", "next_stage", "return_to_title"}:
                item["target_id"] = _label(action.get("target_id", ""), f"{field}.target_id", optional=True)
            normalized_actions.append(item)
        normalized_events.append({"id": eid, "name": _label(event.get("name", eid), f"events[{index}].name"),
                                  "trigger": trigger, "actions": normalized_actions})
    normalized["events"] = normalized_events

    for stage in normalized_stages:
        missing = set(stage["clear_reward_ids"]) - reward_ids
        if missing:
            raise ValueError(f"stage {stage['id']} references unknown rewards: {', '.join(sorted(missing))}")
        if stage["clear_event_id"] and stage["clear_event_id"] not in event_ids:
            raise ValueError(f"stage {stage['id']} references unknown event: {stage['clear_event_id']}")
    for event in normalized_events:
        for action in event["actions"]:
            if action["type"] == "grant_reward" and action["reward_id"] not in reward_ids:
                raise ValueError(f"event {event['id']} references unknown reward: {action['reward_id']}")
            if action["type"] == "unlock_stage" and action["target_id"] not in stage_ids:
                raise ValueError(f"event {event['id']} references unknown stage: {action['target_id']}")
    return normalized


def read_kart_project(path: Path) -> dict[str, Any]:
    if path.stat().st_size > 256_000:
        raise ValueError("kart project JSON must be 256KB or smaller")
    return validate_kart_project(json.loads(path.read_text(encoding="utf-8-sig")))
