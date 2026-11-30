using System;
using System.Collections.Generic;
using UnityEngine;

namespace ToUnityWorkbench.Content
{
    [Serializable] public sealed class StoryProjectData { public string schema; public StoryDefinition[] stories; }
    [Serializable] public sealed class StoryDefinition { public string id; public string title; public string start_node; public StoryNode[] nodes; }
    [Serializable] public sealed class StoryNode { public string id; public string speaker; public string text; public StoryChoice[] choices; public StoryAction[] actions; }
    [Serializable] public sealed class StoryChoice { public string label; public string next_node; public StoryCondition[] conditions; public StoryAction[] actions; }
    [Serializable] public sealed class StoryCondition { public string type; public string flag_id; public bool value; }
    [Serializable] public sealed class StoryAction { public string type; public string character_id; public string flag_id; public bool value; public string ending_id; public string event_id; }

    /// <summary>Minimal IMGUI dialogue runner. Story JSON is data; only explicit action types are allowed.</summary>
    public sealed class ToStoryRuntime : MonoBehaviour
    {
        [SerializeField] private TextAsset storyJson;
        [SerializeField] private bool showBuiltInDialogue = true;
        public Action<string> CharacterJoined;
        public Action<string> EndingRequested;
        public Action<string> EventRequested;
        public readonly HashSet<string> Party = new HashSet<string>();
        public readonly Dictionary<string, bool> Flags = new Dictionary<string, bool>();
        private StoryProjectData data;
        private StoryDefinition activeStory;
        private StoryNode activeNode;
        private string error;

        private void Awake()
        {
            if (storyJson != null) Load(storyJson.text);
        }

        public bool Load(string json)
        {
            try { data = JsonUtility.FromJson<StoryProjectData>(json); }
            catch (Exception exception) { error = exception.Message; return false; }
            if (data == null || data.schema != "to.unity.story.v1" || data.stories == null)
            { error = "Unsupported story schema (expected to.unity.story.v1)."; data = null; return false; }
            error = null; return true;
        }

        public bool StartStory(string storyId)
        {
            if (data == null) { Debug.LogWarning("[To Story] Load a valid story JSON first.", this); return false; }
            foreach (var story in data.stories)
            {
                if (story == null || story.id != storyId) continue;
                activeStory = story; activeNode = FindNode(story, story.start_node);
                if (activeNode == null) { Debug.LogError("[To Story] Start node is missing: " + story.start_node, this); activeStory = null; return false; }
                RunActions(activeNode.actions); return true;
            }
            Debug.LogWarning("[To Story] Unknown story ID: " + storyId, this); return false;
        }

        public bool TriggerEvent(string eventId)
        {
            if (activeStory == null || string.IsNullOrEmpty(eventId)) return false;
            foreach (var action in activeNode.actions ?? new StoryAction[0])
                if (action != null && action.type == "call_event" && action.event_id == eventId) return true;
            if (EventRequested != null) EventRequested.Invoke(eventId);
            return true;
        }

        public void Advance()
        {
            if (activeStory == null || activeNode == null) return;
            if (activeNode.choices != null && activeNode.choices.Length > 0) return;
            activeNode = null; activeStory = null;
        }

        public bool Choose(int index)
        {
            if (activeNode == null || activeNode.choices == null || index < 0 || index >= activeNode.choices.Length) return false;
            var choice = activeNode.choices[index];
            if (!ConditionsPass(choice.conditions)) return false;
            RunActions(choice.actions);
            var next = FindNode(activeStory, choice.next_node);
            if (next == null) { Debug.LogError("[To Story] Choice destination is missing: " + choice.next_node, this); return false; }
            activeNode = next; RunActions(activeNode.actions); return true;
        }

        private void OnGUI()
        {
            if (activeStory == null || activeNode == null || !showBuiltInDialogue) return;
            float width = Mathf.Min(Screen.width - 40, 760); var rect = new Rect((Screen.width-width)/2, Screen.height-230, width, 200);
            GUILayout.BeginArea(rect, GUI.skin.box); GUILayout.Label(string.IsNullOrEmpty(activeNode.speaker) ? activeStory.title : activeNode.speaker, GUI.skin.label);
            GUILayout.Label(activeNode.text, GUILayout.MinHeight(70));
            if (activeNode.choices != null && activeNode.choices.Length > 0)
            {
                for (int i=0; i<activeNode.choices.Length; i++)
                {
                    var choice = activeNode.choices[i];
                    if (choice != null && ConditionsPass(choice.conditions) && GUILayout.Button(choice.label)) Choose(i);
                }
            }
            else if (GUILayout.Button("次へ")) Advance();
            GUILayout.EndArea();
        }

        private bool ConditionsPass(StoryCondition[] conditions)
        {
            if (conditions == null) return true;
            foreach (var condition in conditions)
            {
                if (condition == null) continue;
                if (condition.type == "flag_equals")
                { bool actual; if (!Flags.TryGetValue(condition.flag_id ?? "", out actual) || actual != condition.value) return false; }
                else { Debug.LogWarning("[To Story] Unsupported condition: " + condition.type, this); return false; }
            }
            return true;
        }

        private void RunActions(StoryAction[] actions)
        {
            if (actions == null) return;
            foreach (var action in actions)
            {
                if (action == null) continue;
                switch (action.type)
                {
                    case "set_flag": Flags[action.flag_id ?? ""] = action.value; break;
                    case "add_party_character": Party.Add(action.character_id); if (CharacterJoined != null) CharacterJoined.Invoke(action.character_id); break;
                    case "remove_party_character": Party.Remove(action.character_id); break;
                    case "enter_ending": if (EndingRequested != null) EndingRequested.Invoke(action.ending_id); break;
                    case "call_event": if (EventRequested != null) EventRequested.Invoke(action.event_id); break;
                    default: Debug.LogWarning("[To Story] Unsupported action: " + action.type, this); break;
                }
            }
        }

        private static StoryNode FindNode(StoryDefinition story, string id)
        {
            if (story == null || story.nodes == null) return null;
            foreach (var node in story.nodes) if (node != null && node.id == id) return node;
            return null;
        }
    }
}
