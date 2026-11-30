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

    /// <summary>Simple dialogue and branching runner. Only explicitly allowed actions are executed.</summary>
    public sealed class ToStoryRuntime : MonoBehaviour
    {
        [SerializeField] private TextAsset storyJson;
        [SerializeField] private ToContentRuntime contentRuntime;
        [SerializeField] private bool showBuiltInDialogue=true;
        public Action<string> CharacterJoined;
        public Action<string> EndingRequested;
        public Action<string> EventRequested;
        public readonly HashSet<string> Party=new HashSet<string>();
        public readonly Dictionary<string,bool> Flags=new Dictionary<string,bool>();
        private StoryProjectData data; private StoryDefinition activeStory; private StoryNode activeNode;
        private void Awake(){if(storyJson!=null)Load(storyJson.text);}
        public bool Load(string json){try{data=JsonUtility.FromJson<StoryProjectData>(json);}catch(Exception e){Debug.LogError("[To Story] JSON parse failed: "+e.Message,this);return false;}if(data==null||data.schema!="to.unity.story.v1"||data.stories==null){Debug.LogError("[To Story] Unsupported story schema.",this);data=null;return false;}return true;}
        public bool StartStory(string storyId){if(data==null)return false;foreach(var s in data.stories)if(s!=null&&s.id==storyId){activeStory=s;activeNode=FindNode(s,s.start_node);if(activeNode==null){activeStory=null;return false;}RunActions(activeNode.actions);return true;}Debug.LogWarning("[To Story] Unknown story ID: "+storyId,this);return false;}
        public bool TriggerEvent(string eventId){if(string.IsNullOrEmpty(eventId))return false;if(contentRuntime!=null)return contentRuntime.TriggerEvent(eventId);if(EventRequested!=null){EventRequested.Invoke(eventId);return true;}Debug.LogWarning("[To Story] No event runtime is connected for "+eventId,this);return false;}
        public void Advance(){if(activeNode==null||activeNode.choices!=null&&activeNode.choices.Length>0)return;activeNode=null;activeStory=null;}
        public bool Choose(int index){if(activeNode==null||activeNode.choices==null||index<0||index>=activeNode.choices.Length)return false;var c=activeNode.choices[index];if(!ConditionsPass(c.conditions))return false;RunActions(c.actions);var next=FindNode(activeStory,c.next_node);if(next==null){Debug.LogError("[To Story] Missing node: "+c.next_node,this);return false;}activeNode=next;RunActions(activeNode.actions);return true;}
        private void OnGUI(){if(activeStory==null||activeNode==null||!showBuiltInDialogue)return;float width=Mathf.Min(Screen.width-40,760);GUILayout.BeginArea(new Rect((Screen.width-width)/2,Screen.height-230,width,200),GUI.skin.box);GUILayout.Label(string.IsNullOrEmpty(activeNode.speaker)?activeStory.title:activeNode.speaker);GUILayout.Label(activeNode.text,GUILayout.MinHeight(70));if(activeNode.choices!=null&&activeNode.choices.Length>0){for(int i=0;i<activeNode.choices.Length;i++){var c=activeNode.choices[i];if(c!=null&&ConditionsPass(c.conditions)&&GUILayout.Button(c.label))Choose(i);}}else if(GUILayout.Button("次へ"))Advance();GUILayout.EndArea();}
        private bool ConditionsPass(StoryCondition[] conditions){if(conditions==null)return true;foreach(var c in conditions){if(c==null)continue;if(c.type!="flag_equals"){Debug.LogWarning("[To Story] Unsupported condition: "+c.type,this);return false;}bool actual;if(!Flags.TryGetValue(c.flag_id??"",out actual)||actual!=c.value)return false;}return true;}
        private void RunActions(StoryAction[] actions){if(actions==null)return;foreach(var a in actions){if(a==null)continue;switch(a.type){case "set_flag":Flags[a.flag_id??""]=a.value;break;case "add_party_character":if(Party.Add(a.character_id)&&CharacterJoined!=null)CharacterJoined.Invoke(a.character_id);break;case "remove_party_character":Party.Remove(a.character_id);break;case "enter_ending":if(EndingRequested!=null)EndingRequested.Invoke(a.ending_id);break;case "call_event":TriggerEvent(a.event_id);break;default:Debug.LogWarning("[To Story] Unsupported action: "+a.type,this);break;}}}
        private static StoryNode FindNode(StoryDefinition s,string id){if(s!=null&&s.nodes!=null)foreach(var n in s.nodes)if(n!=null&&n.id==id)return n;return null;}
    }
}
