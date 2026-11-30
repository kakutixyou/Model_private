using System;
using System.Collections.Generic;
using UnityEngine;

namespace ToUnityWorkbench.Racing
{
    [Serializable] public sealed class KartCharacterCatalog { public string schema; public string default_character_id; public KartCharacterData[] characters; }
    [Serializable] public sealed class KartCharacterStats { public float max_speed, acceleration, handling, boost; }
    [Serializable] public sealed class KartCharacterData
    {
        public string id, name, description, visual_asset, selection_image, unlock_reward_id;
        public KartCharacterStats stats;
    }

    /// <summary>Prototype IMGUI character selection screen driven by an editable, ID-based JSON catalog.</summary>
    public sealed class ToKartCharacterSelect : MonoBehaviour
    {
        [SerializeField] private TextAsset catalogJson;
        [SerializeField] private bool showSelectionScreen = true;
        public Action<KartCharacterData> CharacterSelected;
        public KartCharacterCatalog Catalog { get; private set; }
        public KartCharacterData Current { get; private set; }
        private readonly HashSet<string> ownedRewardIds = new HashSet<string>();
        private int selectedIndex;
        private Vector2 scroll;

        private void Awake() { if (catalogJson != null) Load(catalogJson.text); }

        public bool Load(string json)
        {
            if (string.IsNullOrWhiteSpace(json)) return false;
            try { Catalog = JsonUtility.FromJson<KartCharacterCatalog>(json); }
            catch (Exception exception) { Debug.LogError("[Kart Select] JSON parse failed: " + exception.Message, this); return false; }
            if (Catalog == null || Catalog.schema != "to.unity.kart.characters.v1" || Catalog.characters == null || Catalog.characters.Length == 0)
            { Debug.LogError("[Kart Select] Unsupported or empty character catalog.", this); Catalog = null; return false; }
            selectedIndex = Array.FindIndex(Catalog.characters, c => c != null && c.id == Catalog.default_character_id);
            if (selectedIndex < 0) selectedIndex = 0;
            return true;
        }

        public void SetOwnedRewards(IEnumerable<string> rewardIds)
        {
            ownedRewardIds.Clear();
            if (rewardIds != null) foreach (var id in rewardIds) if (!string.IsNullOrEmpty(id)) ownedRewardIds.Add(id);
        }

        public bool IsUnlocked(KartCharacterData character) => character != null &&
            (string.IsNullOrEmpty(character.unlock_reward_id) || ownedRewardIds.Contains(character.unlock_reward_id));

        public bool Select(string characterId)
        {
            if (Catalog == null) return false;
            for (int i = 0; i < Catalog.characters.Length; i++)
            {
                var character = Catalog.characters[i];
                if (character == null || character.id != characterId || !IsUnlocked(character)) continue;
                selectedIndex = i;
                Current = character;
                showSelectionScreen = false;
                CharacterSelected?.Invoke(character);
                return true;
            }
            return false;
        }

        private void OnGUI()
        {
            if (!showSelectionScreen || Catalog == null) return;
            GUILayout.BeginArea(new Rect(20, 20, Mathf.Min(Screen.width - 40, 820), Screen.height - 40), GUI.skin.box);
            GUILayout.Label("キャラクターを選択", GUI.skin.GetStyle("boldLabel"));
            scroll = GUILayout.BeginScrollView(scroll);
            foreach (var character in Catalog.characters)
            {
                if (character == null) continue;
                bool unlocked = IsUnlocked(character);
                GUILayout.BeginVertical(GUI.skin.box);
                if (!unlocked) GUI.enabled = false;
                if (GUILayout.Button(character.name + (unlocked ? "" : "  🔒 解放条件: " + character.unlock_reward_id)))
                {
                    if (unlocked) Select(character.id);
                }
                GUI.enabled = true;
                GUILayout.Label(character.description ?? "");
                if (character.stats != null)
                    GUILayout.Label($"速度 {character.stats.max_speed:0.#}  加速 {character.stats.acceleration:0.#}  ハンドリング {character.stats.handling:0.#}  ブースト {character.stats.boost:0.#}");
                var sprite = LoadSprite(character.selection_image);
                if (sprite != null) GUILayout.Label(sprite.texture, GUILayout.Width(96), GUILayout.Height(96));
                GUILayout.EndVertical();
            }
            GUILayout.EndScrollView();
            GUILayout.EndArea();
        }

        private static Texture LoadSprite(string path)
        {
            if (string.IsNullOrEmpty(path) || path.Contains("..") || path.StartsWith("/")) return null;
            return Resources.Load<Sprite>(path)?.texture;
        }
    }
}
