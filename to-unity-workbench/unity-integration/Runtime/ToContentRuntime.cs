using System;
using System.Collections.Generic;
using UnityEngine;

namespace ToUnityWorkbench.Content
{
    [Serializable]
    public sealed class ContentProjectData
    {
        public string schema;
        public ContentProjectInfo project;
        public ContentCharacter[] characters;
        public ContentEvent[] events;
        public ContentStage stage;
    }

    [Serializable]
    public sealed class ContentProjectInfo
    {
        public string title;
        public string mode;
        public string starting_scene;
    }

    [Serializable]
    public sealed class ContentCharacter
    {
        public string id;
        public string name;
        public ContentStats stats;
        public string[] skills;
        public ContentEquipment equipment;
        public ContentAppearance appearance;
    }

    [Serializable]
    public sealed class ContentStats
    {
        public int hp;
        public int mp;
        public int attack;
        public int defense;
        public int speed;
    }

    [Serializable]
    public sealed class ContentEquipment
    {
        public string weapon;
    }

    [Serializable]
    public sealed class ContentAppearance
    {
        public string model_asset;
        public string animation_asset;
        public ContentAnimations animations;
    }

    [Serializable]
    public sealed class ContentAnimations
    {
        public string idle;
        public string walk;
        public string attack;
    }

    [Serializable]
    public sealed class ContentEvent
    {
        public string id;
        public string trigger;
        public ContentCondition[] conditions;
        public ContentAction[] actions;
    }

    [Serializable]
    public sealed class ContentCondition
    {
        public string type;
        public string character_id;
        public string flag_id;
        public bool value;
    }

    [Serializable]
    public sealed class ContentAction
    {
        public string type;
        public string character_id;
        public string ending_id;
        public string flag_id;
        public bool value;
        public ContentBattle battle;
    }

    [Serializable]
    public sealed class ContentBattle
    {
        public ContentEnemyChoice[] enemies;
        public float base_chance_percent;
        public int first_step;
        public int step_interval;
        public float step_increase_percent;
        public bool heal_after_battle;
    }

    [Serializable]
    public sealed class ContentEnemyChoice
    {
        public string enemy_id;
        public float weight;
    }

    [Serializable]
    public sealed class ContentStage
    {
        public int width;
        public int height;
        public string background_asset;
        public Dictionary<string, string> terrain_assets;
        public ContentTile[] tiles;
    }

    [Serializable]
    public sealed class ContentTile
    {
        public int x;
        public int y;
        public string terrain;
        public string asset;
    }

    public sealed class ContentBattleRequest
    {
        public readonly string EventId;
        public readonly string EnemyId;
        public readonly bool HealAfterBattle;

        public ContentBattleRequest(string eventId, string enemyId, bool healAfterBattle)
        {
            EventId = eventId;
            EnemyId = enemyId;
            HealAfterBattle = healAfterBattle;
        }
    }

    /// <summary>
    /// Executes allowlisted content actions only. Connect callbacks to the game's own
    /// battle, dialogue, ending and health systems; content JSON is never treated as code.
    /// </summary>
    public sealed class ToContentRuntime : MonoBehaviour
    {
        [SerializeField] private TextAsset contentJson;
        [SerializeField] private bool logEvents = true;

        public Action<ContentBattleRequest> BattleRequested;
        public Action<string> EndingRequested;
        public Action<string> DialogueRequested;
        public Action FullHealRequested;

        public ContentProjectData Data { get; private set; }
        public readonly List<string> Party = new List<string>();
        public readonly Dictionary<string, bool> Flags = new Dictionary<string, bool>();

        private readonly Dictionary<string, int> walkedSteps = new Dictionary<string, int>();
        private readonly Dictionary<string, int> encounterChecks = new Dictionary<string, int>();
        private ContentBattleRequest activeBattle;

        private void Awake()
        {
            if (contentJson != null)
                Load(contentJson.text);
        }

        public bool Load(string json)
        {
            if (string.IsNullOrWhiteSpace(json))
            {
                Debug.LogError("[To Content] Content JSON is empty.", this);
                return false;
            }

            ContentProjectData parsed;
            try
            {
                parsed = JsonUtility.FromJson<ContentProjectData>(json);
            }
            catch (Exception exception)
            {
                Debug.LogError("[To Content] Could not parse content JSON: " + exception.Message, this);
                return false;
            }

            if (parsed == null || parsed.schema != "to.unity.content.v1")
            {
                Debug.LogError("[To Content] Unsupported schema. Expected to.unity.content.v1.", this);
                return false;
            }

            Data = parsed;
            if (Data.characters == null) Data.characters = new ContentCharacter[0];
            if (Data.events == null) Data.events = new ContentEvent[0];
            if (logEvents) Debug.Log("[To Content] Loaded " + Data.characters.Length + " characters and " + Data.events.Length + " events.", this);
            return true;
        }

        /// <summary>Call from the game's interaction, item, skill, quest or combat hooks.</summary>
        public void Trigger(string trigger, string contextId = null)
        {
            if (Data == null || string.IsNullOrEmpty(trigger)) return;
            foreach (var contentEvent in Data.events)
            {
                if (contentEvent == null || contentEvent.trigger != trigger || !ConditionsPass(contentEvent)) continue;
                Execute(contentEvent, contextId);
            }
        }

        /// <summary>Call with the number of player steps since the last update.</summary>
        public void OnPlayerSteps(int steps)
        {
            if (Data == null || steps <= 0 || activeBattle != null) return;
            foreach (var contentEvent in Data.events)
            {
                if (contentEvent == null || contentEvent.trigger != "walk_steps" || !ConditionsPass(contentEvent)) continue;
                var action = FirstBattleAction(contentEvent);
                if (action == null || action.battle == null) continue;

                var id = contentEvent.id ?? string.Empty;
                int total;
                walkedSteps.TryGetValue(id, out total);
                total = total > int.MaxValue - steps ? int.MaxValue : total + steps;
                walkedSteps[id] = total;

                var battle = action.battle;
                int interval = Mathf.Max(1, battle.step_interval);
                int firstCheck = battle.first_step > 0 ? battle.first_step : interval;
                int checks;
                encounterChecks.TryGetValue(id, out checks);
                int nextCheck = firstCheck + checks * interval;
                while (total >= nextCheck && activeBattle == null)
                {
                    float chance = Mathf.Clamp(battle.base_chance_percent + checks * battle.step_increase_percent, 0f, 100f);
                    checks++;
                    encounterChecks[id] = checks;
                    nextCheck = firstCheck + checks * interval;
                    if (UnityEngine.Random.value * 100f < chance)
                    {
                        StartBattle(contentEvent, action);
                        break;
                    }
                }
            }
        }

        /// <summary>Call once when the active battle finishes.</summary>
        public void CompleteBattle(bool won)
        {
            if (activeBattle == null) return;
            if (activeBattle.HealAfterBattle && FullHealRequested != null)
                FullHealRequested.Invoke();
            if (logEvents) Debug.Log("[To Content] Battle ended (won=" + won + ", event=" + activeBattle.EventId + ").", this);
            activeBattle = null;
        }

        private bool ConditionsPass(ContentEvent contentEvent)
        {
            if (contentEvent.conditions == null) return true;
            foreach (var condition in contentEvent.conditions)
            {
                if (condition == null) continue;
                switch (condition.type)
                {
                    case "party_has":
                        if (!Party.Contains(condition.character_id)) return false;
                        break;
                    case "party_not_has":
                        if (Party.Contains(condition.character_id)) return false;
                        break;
                    case "flag_equals":
                        bool flag;
                        if (!Flags.TryGetValue(condition.flag_id ?? string.Empty, out flag) || flag != condition.value) return false;
                        break;
                    default:
                        // Unknown conditions fail closed rather than silently granting actions.
                        if (logEvents) Debug.LogWarning("[To Content] Unsupported condition '" + condition.type + "' in " + contentEvent.id, this);
                        return false;
                }
            }
            return true;
        }

        private void Execute(ContentEvent contentEvent, string contextId)
        {
            if (contentEvent.actions == null) return;
            foreach (var action in contentEvent.actions)
            {
                if (action == null) continue;
                switch (action.type)
                {
                    case "add_party_character":
                        if (HasCharacter(action.character_id) && !Party.Contains(action.character_id)) Party.Add(action.character_id);
                        else if (logEvents) Debug.LogWarning("[To Content] Unknown or already recruited character: " + action.character_id, this);
                        break;
                    case "remove_party_character":
                        Party.Remove(action.character_id);
                        break;
                    case "set_flag":
                        Flags[action.flag_id ?? string.Empty] = action.value;
                        break;
                    case "enter_ending":
                        if (EndingRequested != null) EndingRequested.Invoke(action.ending_id);
                        break;
                    case "play_dialogue":
                        if (DialogueRequested != null) DialogueRequested.Invoke(contextId ?? action.ending_id);
                        break;
                    case "force_battle":
                    case "random_battle":
                        StartBattle(contentEvent, action);
                        break;
                    default:
                        if (logEvents) Debug.LogWarning("[To Content] Unsupported action '" + action.type + "' in " + contentEvent.id, this);
                        break;
                }
            }
        }

        private void StartBattle(ContentEvent contentEvent, ContentAction action)
        {
            if (activeBattle != null || action.battle == null) return;
            var enemyId = ChooseEnemy(action.battle.enemies);
            if (string.IsNullOrEmpty(enemyId))
            {
                if (logEvents) Debug.LogWarning("[To Content] Battle action has no valid weighted enemy choices: " + contentEvent.id, this);
                return;
            }
            activeBattle = new ContentBattleRequest(contentEvent.id, enemyId, action.battle.heal_after_battle);
            if (BattleRequested != null) BattleRequested.Invoke(activeBattle);
            else if (logEvents) Debug.Log("[To Content] Battle requested: " + enemyId + " (connect BattleRequested to start combat).", this);
        }

        private static ContentAction FirstBattleAction(ContentEvent contentEvent)
        {
            if (contentEvent.actions == null) return null;
            foreach (var action in contentEvent.actions)
                if (action != null && (action.type == "force_battle" || action.type == "random_battle")) return action;
            return null;
        }

        private static string ChooseEnemy(ContentEnemyChoice[] choices)
        {
            if (choices == null) return null;
            float total = 0f;
            foreach (var choice in choices)
                if (choice != null && !string.IsNullOrEmpty(choice.enemy_id) && choice.weight > 0f) total += choice.weight;
            if (total <= 0f) return null;
            float roll = UnityEngine.Random.value * total;
            foreach (var choice in choices)
            {
                if (choice == null || string.IsNullOrEmpty(choice.enemy_id) || choice.weight <= 0f) continue;
                roll -= choice.weight;
                if (roll <= 0f) return choice.enemy_id;
            }
            return null;
        }

        private bool HasCharacter(string id)
        {
            if (Data.characters == null) return false;
            foreach (var character in Data.characters)
                if (character != null && character.id == id) return true;
            return false;
        }
    }
}
