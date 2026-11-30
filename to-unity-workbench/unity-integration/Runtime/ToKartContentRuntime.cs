using System;
using System.Collections.Generic;
using UnityEngine;

namespace ToUnityWorkbench.Racing
{
    [Serializable] public sealed class KartProjectData
    {
        public string schema;
        public KartProjectInfo project;
        public KartKartSettings kart;
        public KartRaceSettings race;
        public KartItemBoxSettings item_box;
        public KartImageSettings images;
        public KartStageData[] stages;
        public KartRewardData[] rewards;
        public KartEventData[] events;
    }

    [Serializable] public sealed class KartProjectInfo { public string title; public string title_scene; public string stage_select_scene; }
    [Serializable] public sealed class KartKartSettings
    {
        public float max_speed, acceleration, turn_speed, drift_turn_multiplier, drift_charge_threshold, boost_speed_bonus, boost_duration;
    }
    [Serializable] public sealed class KartRaceSettings { public int total_laps, checkpoint_count; }
    [Serializable] public sealed class KartItemBoxSettings { public float rotate_speed, respawn_delay, grant_boost_duration; }
    [Serializable] public sealed class KartImageSettings { public string kart, skin; }
    [Serializable] public sealed class KartStageData
    {
        public string id, name, scene_id, thumbnail;
        public string[] clear_reward_ids;
        public string clear_event_id;
    }
    [Serializable] public sealed class KartRewardData { public string id, type, name, image; public int amount; }
    [Serializable] public sealed class KartEventData { public string id, name, trigger; public KartEventAction[] actions; }
    [Serializable] public sealed class KartEventAction { public string type, reward_id, target_id; }

    /// <summary>Allow-listed event dispatcher; JSON never invokes arbitrary code or filesystem paths.</summary>
    public sealed class ToKartContentRuntime : MonoBehaviour
    {
        [SerializeField] private TextAsset projectJson;
        [SerializeField] private bool logEvents = true;
        public Action<KartRewardData> RewardGranted;
        public Action<string> EndingRequested;
        public Action<string> StageUnlocked;
        public Action<string> RetryRequested;
        public Action<string> NextStageRequested;
        public Action TitleRequested;
        public KartProjectData Data { get; private set; }
        private readonly HashSet<string> grantedUnlockIds = new HashSet<string>();
        private readonly HashSet<string> unlockedStageIds = new HashSet<string>();

        private void Awake() { if (projectJson != null) Load(projectJson.text); }

        public bool Load(string json)
        {
            if (string.IsNullOrWhiteSpace(json)) return Fail("Kart JSON is empty.");
            KartProjectData parsed;
            try { parsed = JsonUtility.FromJson<KartProjectData>(json); }
            catch (Exception exception) { return Fail("Kart JSON parse failed: " + exception.Message); }
            if (parsed == null || parsed.schema != "to.unity.kart.v1" || parsed.project == null || parsed.kart == null || parsed.race == null || parsed.item_box == null || parsed.images == null || parsed.stages == null || parsed.rewards == null || parsed.events == null)
                return Fail("Kart JSON has an unsupported schema or is missing required data.");
            if (parsed.kart.max_speed <= 0 || parsed.kart.acceleration <= 0 || parsed.kart.turn_speed <= 0 || parsed.kart.drift_turn_multiplier <= 0 || parsed.kart.drift_charge_threshold <= 0 || parsed.kart.boost_speed_bonus <= 0 || parsed.kart.boost_duration <= 0 || parsed.race.total_laps <= 0 || parsed.race.checkpoint_count <= 0 || parsed.item_box.rotate_speed <= 0 || parsed.item_box.respawn_delay <= 0 || parsed.item_box.grant_boost_duration <= 0)
                return Fail("Kart handling, race, and item-box settings must be positive.");
            Data = parsed;
            grantedUnlockIds.Clear();
            unlockedStageIds.Clear();
            if (Data.stages.Length > 0) unlockedStageIds.Add(Data.stages[0].id);
            return true;
        }

        public bool IsStageUnlocked(string stageId) => unlockedStageIds.Contains(stageId);
        public KartStageData FindStage(string stageId)
        {
            if (Data == null) return null;
            foreach (var stage in Data.stages) if (stage != null && stage.id == stageId) return stage;
            return null;
        }
        public KartRewardData FindReward(string rewardId)
        {
            if (Data == null) return null;
            foreach (var reward in Data.rewards) if (reward != null && reward.id == rewardId) return reward;
            return null;
        }
        public Sprite LoadImage(string resourcesPath)
        {
            if (string.IsNullOrEmpty(resourcesPath) || resourcesPath.Contains("..") || resourcesPath.StartsWith("/")) return null;
            return Resources.Load<Sprite>(resourcesPath);
        }
        public bool TriggerEvent(string eventId)
        {
            if (Data == null || string.IsNullOrEmpty(eventId)) return false;
            foreach (var item in Data.events)
            {
                if (item == null || item.id != eventId || item.actions == null) continue;
                foreach (var action in item.actions) Execute(action);
                if (logEvents) Debug.Log("[Kart Content] Event: " + eventId, this);
                return true;
            }
            if (logEvents) Debug.LogWarning("[Kart Content] Unknown event ID: " + eventId, this);
            return false;
        }
        public bool CompleteStage(string stageId)
        {
            var stage = FindStage(stageId);
            if (stage == null) return false;
            if (stage.clear_reward_ids != null) foreach (var rewardId in stage.clear_reward_ids) GrantReward(rewardId);
            return string.IsNullOrEmpty(stage.clear_event_id) || TriggerEvent(stage.clear_event_id);
        }
        public void ApplyKartSettings(ToKartController controller)
        {
            if (controller == null || Data == null) return;
            var s = Data.kart;
            controller.Configure(s.max_speed, s.acceleration, s.turn_speed, s.drift_turn_multiplier,
                s.drift_charge_threshold, s.boost_speed_bonus, s.boost_duration);
        }
        public void ApplyRaceSettings(ToRaceCheckpoint checkpoint)
        {
            if (checkpoint == null || Data == null) return;
            checkpoint.Configure(Data.race.checkpoint_count, Data.race.total_laps);
        }
        public void ApplyItemBoxSettings(ToItemBoxTrigger itemBox)
        {
            if (itemBox == null || Data == null) return;
            var s = Data.item_box;
            itemBox.Configure(s.rotate_speed, s.respawn_delay, s.grant_boost_duration);
        }
        private void Execute(KartEventAction action)
        {
            if (action == null) return;
            switch (action.type)
            {
                case "grant_reward": GrantReward(action.reward_id); break;
                case "play_ending": EndingRequested?.Invoke(action.target_id); break;
                case "return_to_title": TitleRequested?.Invoke(); break;
                case "retry_stage": RetryRequested?.Invoke(action.target_id); break;
                case "next_stage": NextStageRequested?.Invoke(action.target_id); break;
                case "unlock_stage":
                    if (FindStage(action.target_id) != null) { unlockedStageIds.Add(action.target_id); StageUnlocked?.Invoke(action.target_id); }
                    else if (logEvents) Debug.LogWarning("[Kart Content] Unknown stage ID: " + action.target_id, this);
                    break;
                default: if (logEvents) Debug.LogWarning("[Kart Content] Unsupported action: " + action.type, this); break;
            }
        }
        private void GrantReward(string rewardId)
        {
            var reward = FindReward(rewardId);
            if (reward == null) { if (logEvents) Debug.LogWarning("[Kart Content] Unknown reward ID: " + rewardId, this); return; }
            if ((reward.type == "kart" || reward.type == "skin") && !grantedUnlockIds.Add(reward.id)) return;
            RewardGranted?.Invoke(reward);
        }
        private bool Fail(string message) { Debug.LogError("[Kart Content] " + message, this); return false; }
    }
}
