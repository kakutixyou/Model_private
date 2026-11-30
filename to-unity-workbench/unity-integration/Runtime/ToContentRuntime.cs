using System;
using System.Collections.Generic;
using UnityEngine;

namespace ToUnityWorkbench.Content
{
    [Serializable] public sealed class ContentProjectData { public string schema; public ContentProjectInfo project; public ContentCharacter[] characters; public ContentEvent[] events; public ContentStage stage; }
    [Serializable] public sealed class ContentProjectInfo { public string title; public string mode; public string starting_scene; }
    [Serializable] public sealed class ContentCharacter { public string id; public string name; public ContentStats stats; public string[] skills; public ContentEquipment equipment; public ContentAppearance appearance; }
    [Serializable] public sealed class ContentStats { public int hp; public int mp; public int attack; public int defense; public int speed; }
    [Serializable] public sealed class ContentEquipment { public string weapon; }
    [Serializable] public sealed class ContentAppearance { public string model_asset; public string animation_asset; public ContentAnimations animations; }
    [Serializable] public sealed class ContentAnimations { public string idle; public string walk; public string attack; }
    [Serializable] public sealed class ContentEvent { public string id; public string display_name; public string trigger; public bool repeatable = true; public ContentCondition[] conditions; public ContentAction[] actions; }
    [Serializable] public sealed class ContentCondition { public string type; public string character_id; public string flag_id; public string item_id; public int amount; public bool value; }
    [Serializable] public sealed class ContentAction { public string type; public string character_id; public string ending_id; public string dialogue_id; public string event_id; public string flag_id; public bool value; public ContentBattle battle; }
    [Serializable] public sealed class ContentBattle { public ContentEnemyChoice[] enemies; public float base_chance_percent; public int first_step; public int step_interval; public float step_increase_percent; public bool heal_after_battle; }
    [Serializable] public sealed class ContentEnemyChoice { public string enemy_id; public float weight; }
    [Serializable] public sealed class ContentStage { public int width; public int height; public string background_asset; public ContentTile[] tiles; }
    [Serializable] public sealed class ContentTile { public int x; public int y; public string terrain; public string asset; }
    public sealed class ContentBattleRequest { public readonly string EventId; public readonly string EnemyId; public readonly bool HealAfterBattle; public ContentBattleRequest(string id,string enemy,bool heal){EventId=id;EnemyId=enemy;HealAfterBattle=heal;} }

    /// <summary>Executes allowlisted content actions only; JSON never invokes arbitrary code.</summary>
    public sealed class ToContentRuntime : MonoBehaviour
    {
        [SerializeField] private TextAsset contentJson;
        [SerializeField] private bool logEvents = true;
        public Action<ContentBattleRequest> BattleRequested;
        public Action<string> EndingRequested;
        public Action<string> DialogueRequested;
        public Action<string> TeleportRequested;
        public Action FullHealRequested;
        public ContentProjectData Data { get; private set; }
        public readonly List<string> Party = new List<string>();
        public readonly Dictionary<string,bool> Flags = new Dictionary<string,bool>();
        private readonly HashSet<string> consumedEvents = new HashSet<string>();
        private readonly Dictionary<string,int> walkedSteps = new Dictionary<string,int>();
        private readonly Dictionary<string,int> encounterChecks = new Dictionary<string,int>();
        private ContentBattleRequest activeBattle;

        private void Awake(){if(contentJson!=null)Load(contentJson.text);}
        public bool Load(string json)
        {
            if(string.IsNullOrWhiteSpace(json)){Debug.LogError("[To Content] Empty JSON.",this);return false;}
            ContentProjectData parsed;
            try{parsed=JsonUtility.FromJson<ContentProjectData>(json);}catch(Exception e){Debug.LogError("[To Content] JSON parse failed: "+e.Message,this);return false;}
            if(parsed==null||parsed.schema!="to.unity.content.v1"){Debug.LogError("[To Content] Unsupported schema.",this);return false;}
            Data=parsed;if(Data.characters==null)Data.characters=new ContentCharacter[0];if(Data.events==null)Data.events=new ContentEvent[0];
            consumedEvents.Clear();walkedSteps.Clear();encounterChecks.Clear();if(logEvents)Debug.Log("[To Content] Loaded content.",this);return true;
        }

        /// <summary>Call a content event by its stable ID from a button, story node, or game script.</summary>
        public bool TriggerEvent(string eventId,string contextId=null)
        {
            var contentEvent=FindEvent(eventId);
            if(contentEvent==null){if(logEvents)Debug.LogWarning("[To Content] Unknown event ID: "+eventId,this);return false;}
            if(!ConditionsPass(contentEvent))return false;
            Execute(contentEvent,contextId);return true;
        }
        public bool Trigger(string trigger,string contextId=null)
        {
            if(Data==null||string.IsNullOrEmpty(trigger))return false;bool ran=false;
            foreach(var e in Data.events)if(e!=null&&e.trigger==trigger&&ConditionsPass(e)){Execute(e,contextId);ran=true;}
            return ran;
        }
        public void OnPlayerSteps(int steps)
        {
            if(Data==null||steps<=0||activeBattle!=null)return;
            foreach(var e in Data.events)
            {
                if(e==null||e.trigger!="walk_steps"||!ConditionsPass(e))continue;
                var action=FirstBattleAction(e);if(action==null||action.battle==null)continue;
                string id=e.id??"";int total;walkedSteps.TryGetValue(id,out total);total=total>int.MaxValue-steps?int.MaxValue:total+steps;walkedSteps[id]=total;
                var b=action.battle;int interval=Mathf.Max(1,b.step_interval);int first=b.first_step>0?b.first_step:interval;int checks;encounterChecks.TryGetValue(id,out checks);
                long next=(long)first+(long)checks*interval;
                while(total>=next&&activeBattle==null){float chance=Mathf.Clamp(b.base_chance_percent+checks*b.step_increase_percent,0,100);checks++;encounterChecks[id]=checks;next=(long)first+(long)checks*interval;if(UnityEngine.Random.value*100f<chance){StartBattle(e,action);break;}}
            }
        }
        public void CompleteBattle(bool won){if(activeBattle==null)return;if(activeBattle.HealAfterBattle&&FullHealRequested!=null)FullHealRequested.Invoke();if(logEvents)Debug.Log("[To Content] Battle ended: "+won,this);activeBattle=null;}

        private ContentEvent FindEvent(string id){if(Data==null||string.IsNullOrEmpty(id))return null;foreach(var e in Data.events)if(e!=null&&e.id==id)return e;return null;}
        private bool ConditionsPass(ContentEvent e)
        {
            if(e.conditions==null)return true;
            foreach(var c in e.conditions){if(c==null)continue;switch(c.type){case "party_has":if(!Party.Contains(c.character_id))return false;break;case "party_not_has":if(Party.Contains(c.character_id))return false;break;case "flag_equals":bool v;if(!Flags.TryGetValue(c.flag_id??"",out v)||v!=c.value)return false;break;default:if(logEvents)Debug.LogWarning("[To Content] Unsupported condition; blocked event: "+c.type,this);return false;}}
            return true;
        }
        private void Execute(ContentEvent e,string context)
        {
            if(e==null||(!e.repeatable&&consumedEvents.Contains(e.id)))return;
            if(e.actions!=null)foreach(var a in e.actions){if(a==null)continue;switch(a.type){
                case "add_party_character":if(HasCharacter(a.character_id)&&!Party.Contains(a.character_id))Party.Add(a.character_id);else if(logEvents)Debug.LogWarning("[To Content] Unknown/already recruited character: "+a.character_id,this);break;
                case "remove_party_character":Party.Remove(a.character_id);break;
                case "set_flag":Flags[a.flag_id??""]=a.value;break;
                case "enter_ending":if(EndingRequested!=null)EndingRequested.Invoke(a.ending_id);break;
                case "play_dialogue":if(DialogueRequested!=null)DialogueRequested.Invoke(a.dialogue_id??context);break;
                case "teleport":if(TeleportRequested!=null)TeleportRequested.Invoke(a.event_id);break;
                case "call_event":TriggerEvent(a.event_id,context);break;
                case "force_battle":case "random_battle":StartBattle(e,a);break;
                default:if(logEvents)Debug.LogWarning("[To Content] Unsupported action: "+a.type,this);break;
            }}
            if(!e.repeatable)consumedEvents.Add(e.id);
        }
        private void StartBattle(ContentEvent e,ContentAction a){if(activeBattle!=null||a.battle==null)return;string enemy=ChooseEnemy(a.battle.enemies);if(string.IsNullOrEmpty(enemy)){if(logEvents)Debug.LogWarning("[To Content] No weighted enemies: "+e.id,this);return;}activeBattle=new ContentBattleRequest(e.id,enemy,a.battle.heal_after_battle);if(BattleRequested!=null)BattleRequested.Invoke(activeBattle);else if(logEvents)Debug.Log("[To Content] Battle requested: "+enemy,this);}
        private static ContentAction FirstBattleAction(ContentEvent e){if(e.actions!=null)foreach(var a in e.actions)if(a!=null&&(a.type=="force_battle"||a.type=="random_battle"))return a;return null;}
        private static string ChooseEnemy(ContentEnemyChoice[] choices){if(choices==null)return null;float total=0;foreach(var c in choices)if(c!=null&&!string.IsNullOrEmpty(c.enemy_id)&&c.weight>0)total+=c.weight;if(total<=0)return null;float roll=UnityEngine.Random.value*total;foreach(var c in choices)if(c!=null&&!string.IsNullOrEmpty(c.enemy_id)&&c.weight>0){roll-=c.weight;if(roll<=0)return c.enemy_id;}return null;}
        private bool HasCharacter(string id){if(Data.characters!=null)foreach(var c in Data.characters)if(c!=null&&c.id==id)return true;return false;}
    }
}
