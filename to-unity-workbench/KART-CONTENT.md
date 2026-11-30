# Kart content data: rewards, images, handling settings, and event IDs

`examples/kart-project.json` is the editable data contract (`to.unity.kart.v1`). Launch the editor with `cd ui && npm run dev`, then open `http://127.0.0.1:5173/kart-editor.html`.

Edit kart max speed, acceleration and steering, drift multiplier/charge, boost strength/duration, lap/checkpoint counts, item-box spin/respawn/boost settings, images, stages, rewards, and event IDs. Import/export is local JSON.

- `kart`, `race`, and `item_box` contain positive numeric settings (`total_laps` and `checkpoint_count` are positive integers).
- `stages[]`: stable ID, name, Unity scene ID, optional thumbnail, clear reward IDs, and clear event ID.
- `rewards[]`: `coins`, `item`, `kart`, or `skin`, amount, name, and optional image.
- `events[]`: triggers `stage_clear`, `reward_acquired`, `stage_selected`, or `manual`; actions are allow-listed (`grant_reward`, `play_ending`, `return_to_title`, `retry_stage`, `next_stage`, `unlock_stage`). The JSON contains IDs only; it cannot execute scripts.
- Image paths are `Resources`-relative with no extension, e.g. `Kart/UI/Rewards/Coin` maps to `Assets/Resources/Kart/UI/Rewards/Coin.png`.

Copy `unity-integration/Runtime/ToKartContentRuntime.cs`, `ToKartController.cs`, `ToRaceCheckpoint.cs`, and `ToItemBoxTrigger.cs` into the Unity project. Attach and assign the JSON TextAsset. `ToKartContentRuntime.ApplyKartSettings`, `ApplyRaceSettings`, and `ApplyItemBoxSettings` apply the validated data to the corresponding components. Connect reward/ending/navigation callbacks to game UI, persistence, and scene loading. Call `CompleteStage(stageId)` once the final result is determined. These scripts are integration samples; Unity compilation, scene wiring, persistence, and the actual UI still require project-level verification.

Run Python checks from `to-unity-workbench/`: `python -m unittest discover -s backend/tests -p 'test_kart*.py'`.
