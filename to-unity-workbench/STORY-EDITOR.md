# Story authoring and Unity playback

The story editor is a separate Tkinter tool so it does not disrupt the existing character/stage editor.

## Run the editor

- Windows: `py -3 story_editor.py`
- macOS/Linux: `python3 story_editor.py`
- Open the example: `py -3 story_editor.py --project examples/story-meet-kana.json`

Create nodes, write dialogue, and add choices as `label | destination_node_id`, one per line. Node actions are JSON arrays of allowlisted action objects. Save validates story IDs and all choice destinations.

## Import into Unity

Copy `unity-integration/Runtime/ToStoryRuntime.cs` to `Assets/ToUnityWorkbench/Runtime/ToStoryRuntime.cs` and let Unity compile. Add `ToStoryRuntime` to a scene GameObject and assign the saved story JSON as a TextAsset. Start a story through your game script:

```csharp
storyRuntime.StartStory("meet_kana");
```

The included IMGUI dialogue panel renders text and choice buttons. Actions support `set_flag`, `add_party_character`, `remove_party_character`, `enter_ending`, and `call_event`. Subscribe to `CharacterJoined`, `EndingRequested`, and `EventRequested` to connect your game's existing systems. `TriggerEvent(eventId)` invokes the event callback; it does not execute content events itself until you connect `EventRequested` to your content runtime.

Choices support `flag_equals` conditions. Unsupported conditions and action types fail closed or produce a warning. Scene transitions, battle, save persistence and richer visual dialogue UI remain game-specific integration work.

Unity compilation/runtime has not been exercised in this repository environment; verify the script against the target Unity version.
