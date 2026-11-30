# Story authoring and Unity playback

## Run the editor

Windows: `py -3 story_editor.py`; macOS/Linux: `python3 story_editor.py`. Load the example with `py -3 story_editor.py --project examples/story-meet-kana.json`.

The GUI edits dialogue nodes, speakers, choice labels and destination IDs without JSON syntax. Node actions are added from a fixed menu (`set_flag`, recruit/remove character, ending, call event) and removed from the list. Save checks duplicate node/story IDs and missing choice destinations.

## Unity setup

Copy `unity-integration/Runtime/ToStoryRuntime.cs` and `ToContentRuntime.cs` to `Assets/ToUnityWorkbench/Runtime/`. Add both components to a scene GameObject. Assign the corresponding JSON TextAssets in Inspector. Connect `ToStoryRuntime.contentRuntime` to the content runtime component.

Start a story from gameplay code with `storyRuntime.StartStory("meet_kana")`. Call a content event by ID using either `contentRuntime.TriggerEvent("recruit_kana")` or `storyRuntime.TriggerEvent("recruit_kana")`. The latter delegates to the assigned content runtime. The IMGUI dialogue window displays dialogue and choice buttons.

Supported story node actions: `set_flag`, `add_party_character`, `remove_party_character`, `enter_ending`, and `call_event`. Event execution uses the content runtime's allowlisted actions and conditions. Events set to `repeatable: false` run once per runtime session. Connect battle, ending and dialogue callbacks to game-specific systems as needed.

The sample is a prototype: its story party/flags are in-memory and separate from content runtime state; persistent save integration, art assets and production UI are not included. Test the imported scripts against the project's Unity version; Unity execution is not available in this repository environment.
