# Kart content data: rewards, images, and event IDs

`examples/kart-project.json` is a small editable project-data contract for the kart sample. It is intentionally separate from `to.unity.content.v1`: kart stages, unlocks, rewards, and racing flow have their own schema (`to.unity.kart.v1`). Validate before importing:

```sh
python -m unittest discover -s backend/tests -p 'test_kart_content.py'
```

## Data fields

- `stages[]`: stable `id`, display `name`, Unity `scene_id`, optional stage thumbnail, `clear_reward_ids`, and optional `clear_event_id`.
- `rewards[]`: stable ID, kind (`coins`, `item`, `kart`, `skin`), display name, quantity, and optional image resource path.
- `events[]`: stable event ID, trigger (`stage_clear`, `reward_acquired`, `stage_selected`, `manual`) and an ordered allow-list of actions.
- Actions: `grant_reward`, `play_ending`, `return_to_title`, `retry_stage`, `next_stage`, `unlock_stage`. They are identifiers, not executable scripts. Unknown actions are rejected by the Python validator and ignored with a Unity warning.
- Images are Unity `Resources` paths without extension, such as `Kart/UI/Rewards/Coin`; put the sprite at `Assets/Resources/Kart/UI/Rewards/Coin.png`. `thumbnail` uses the same convention. Missing images return `null` and should show the UI's placeholder.

## Unity connection

Copy `unity-integration/Runtime/ToKartContentRuntime.cs` into `Assets/ToUnityWorkbench/Runtime/`, attach `ToKartContentRuntime` to a scene object, and assign `kart-project.json` as `projectJson`. Subscribe game UI/scene handlers to its callbacks. Example responsibilities:

- `RewardGranted`: add coins/items or unlock a kart/skin, then show the clear reward panel.
- `EndingRequested`: play the ending keyed by the supplied ID.
- `TitleRequested`: load the title screen.
- `RetryRequested` / `NextStageRequested`: reload the current stage or advance using the project's stage order.
- `StageUnlocked`: refresh the stage-select UI.

Call `CompleteStage(stageId)` once the race result is final. It grants the stage's configured clear rewards, then dispatches its clear event. `TriggerEvent(eventId)` is also available for custom flow, including reward-acquired events. The sample deliberately leaves scene loading, save persistence, race ranking, and ending presentation to your game's systems; do not treat these prototype callbacks as a finished save/UI layer.

## Validation and tests

`workbench_core.kart_content.validate_kart_project()` checks schema, safe IDs, unique entries, known reward/stage references, allow-listed triggers/actions, non-negative integer amounts, and Resources-relative image paths. Run the tests from `to-unity-workbench/` with Python; Unity Editor validation is still required for runtime compilation and actual asset loading.
