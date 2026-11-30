using System;
using System.Collections.Generic;
using UnityEngine;

namespace ToUnityWorkbench.Racing
{
    [Serializable] public sealed class KartProjectData
    {
        public string schema;
        public KartProjectInfo project;
        public KartStageData[] stages;
        public KartRewardData[] rewards;
        public KartEventData[] events;
    }

    [Serializable] public sealed class KartProjectInfo
    {
        public string title;
        public string title_scene;
        public string stage_select_scene;
    }

    [Serializable] public sealed class KartStageData
    {
        public string id;
        public string name;
        public string scene_id;
        public string thumbnail;
        public string[] clear_reward_ids;
        public string clear_event_id;
    }

    [Serializable] public sealed class KartRewardData
    {
        public string id;
        public string type;
        public string name;
        public int amount;
        public string image;
    }

    [Serializable] public sealed class KartEventData
    {
        public string id;
        public string name;
        public string trigger;
        public KartEventAction[] actions;
    }

    [Serializable] public sealed class KartEventAction
    {
        public string type;
        public string reward_id;
        public string target_id;
    }

    /// <summary>
    /// Allow-listed event dispatcher for kart rewards and navigation. Connect callbacks to
    /// game-specific UI/scene systems; JSON cannot invoke arbitrary methods or load file paths.
    /// </summary>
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
        private readonly HashSet<string> grantedRewardIds = new HashSet<string>();
        private readonly HashSet<string> unlockedStageIds = new HashSet<string>();

        private void Awake()
        {
            if (projectJson != null) Load(projectJson.text);
        }

        public bool Load(string json)
        {
            if (string.IsNullOrWhiteSpace(json)) return Fail("Kart JSON is empty.");
            KartProjectData parsed;
            try { parsed = JsonUtility.FromJson<KartProjectData>(json); }
            catch (Exception exception) { return Fail("Kart JSON parse failed: " + exception.Message); }
            if (parsed == null || parsed.schema != "to.unity.kart.v1" || parsed.stages == null || parsed.rewards == null || parsed.events == null)
                return Fail("Kart JSON has an unsupported schema or is missing arrays.");
            Data = parsed;
            grantedRewardIds.Clear();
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
                if (item == null || item.id != eventId) continue;
                if (item.actions == null) return false;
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
            if (stage.clear_reward_ids != null)
                foreach (var rewardId in stage.clear_reward_ids) GrantReward(rewardId);
            return string.IsNullOrEmpty(stage.clear_event_id) || TriggerEvent(stage.clear_event_id);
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
                    if (FindStage(action.target_id) != null)
                    {
                        unlockedStageIds.Add(action.target_id);
                        StageUnlocked?.Invoke(action.target_id);
                    }
                    else if (logEvents) Debug.LogWarning("[Kart Content] Unknown stage ID: " + action.target_id, this);
                    break;
                default:
                    if (logEvents) Debug.LogWarning("[Kart Content] Unsupported action: " + action.type, this);
                    break;
            }
        }

        private void GrantReward(string rewardId)
        {
            var reward = FindReward(rewardId);
            if (reward == null) { if (logEvents) Debug.LogWarning("[Kart Content] Unknown reward ID: " + rewardId, this); return; }
            // Duplicate IDs are allowed to grant stackable currency/items repeatedly; unlockables are idempotent.
            if ((reward.type == "kart" || reward.type == "skin") && !grantedRewardIds.Add(reward.id)) return;
            RewardGranted?.Invoke(reward);
        }

        private bool Fail(string message)
        {
            Debug.LogError("[Kart Content] " + message, this);
            return false;
        }
    }
}
