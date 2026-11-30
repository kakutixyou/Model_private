#if UNITY_EDITOR
using System;
using System.IO;
using UnityEditor;
using UnityEngine;
using ToUnityWorkbench.Content;

namespace ToUnityWorkbench.Editor
{
    public sealed class ToContentImporter : EditorWindow
    {
        private const string Destination = "Assets/ToUnityWorkbench/Content/content-project.json";
        private string sourcePath = string.Empty;
        private string message = "コンテンツJSONを選択し、検証してUnityプロジェクトへコピーします。";
        private Vector2 scroll;
        private string report = string.Empty;

        [MenuItem("Tools/To/Workbench/コンテンツJSONをUnityへ取り込む")]
        private static void Open()
        {
            GetWindow<ToContentImporter>("コンテンツJSON");
        }

        private void OnGUI()
        {
            EditorGUILayout.LabelField("To Unity Workbench — コンテンツ取り込み", EditorStyles.boldLabel);
            EditorGUILayout.HelpBox(message, MessageType.Info);
            EditorGUILayout.BeginHorizontal();
            EditorGUILayout.TextField("JSONファイル", sourcePath);
            if (GUILayout.Button("参照...", GUILayout.Width(90)))
                sourcePath = EditorUtility.OpenFilePanel("to.unity.content.v1 JSON", string.Empty, "json");
            EditorGUILayout.EndHorizontal();

            using (new EditorGUI.DisabledScope(string.IsNullOrEmpty(sourcePath) || !File.Exists(sourcePath)))
            {
                if (GUILayout.Button("検証してUnityへコピー", GUILayout.Height(32))) Import();
            }

            if (!string.IsNullOrEmpty(report))
            {
                EditorGUILayout.Space();
                EditorGUILayout.LabelField("検証結果", EditorStyles.boldLabel);
                scroll = EditorGUILayout.BeginScrollView(scroll, GUILayout.MinHeight(120));
                EditorGUILayout.TextArea(report, GUILayout.ExpandHeight(true));
                EditorGUILayout.EndScrollView();
            }
        }

        private void Import()
        {
            string json;
            ContentProjectData data;
            try
            {
                json = File.ReadAllText(sourcePath);
                data = JsonUtility.FromJson<ContentProjectData>(json);
            }
            catch (Exception exception)
            {
                message = "JSONを読み込めません: " + exception.Message;
                report = string.Empty;
                return;
            }

            string validation = Validate(data);
            if (!string.IsNullOrEmpty(validation))
            {
                message = "検証に失敗しました。Unityへのコピーは行っていません。";
                report = validation;
                return;
            }

            if (File.Exists(Destination) && !EditorUtility.DisplayDialog(
                    "コンテンツJSONを置き換えますか？", Destination + " を新しい内容で置き換えます。", "置き換える", "キャンセル"))
                return;

            try
            {
                Directory.CreateDirectory(Path.GetDirectoryName(Destination));
                File.WriteAllText(Destination, json);
                AssetDatabase.ImportAsset(Destination, ImportAssetOptions.ForceUpdate);
                var textAsset = AssetDatabase.LoadAssetAtPath<TextAsset>(Destination);
                if (textAsset == null) throw new IOException("UnityがJSONをTextAssetとして読み込めませんでした。");
                Selection.activeObject = textAsset;
                EditorGUIUtility.PingObject(textAsset);
                message = "Unityへ取り込みました。ToContentRuntime の contentJson にこのTextAssetを設定してください。";
                report = "配置先: " + Destination + "\nキャラクター: " + data.characters.Length + "\nイベント: " + data.events.Length;
            }
            catch (Exception exception)
            {
                message = "取り込みに失敗しました: " + exception.Message;
            }
        }

        private static string Validate(ContentProjectData data)
        {
            if (data == null) return "JSONをオブジェクトとして読み取れません。";
            if (data.schema != "to.unity.content.v1") return "schema は to.unity.content.v1 である必要があります。";
            if (data.project == null) return "project がありません。";
            if (data.characters == null) data.characters = new ContentCharacter[0];
            if (data.events == null) data.events = new ContentEvent[0];
            var messages = new System.Collections.Generic.List<string>();
            var ids = new System.Collections.Generic.HashSet<string>(StringComparer.Ordinal);
            foreach (var character in data.characters)
            {
                if (character == null || string.IsNullOrWhiteSpace(character.id)) { messages.Add("キャラクターIDが空です。"); continue; }
                if (!ids.Add(character.id)) messages.Add("キャラクターIDが重複しています: " + character.id);
            }
            var supportedTriggers = new System.Collections.Generic.HashSet<string>(new[] {
                "interact", "enter_area", "use_item", "use_skill", "defeat_enemy", "quest_condition", "walk_steps"
            }, StringComparer.Ordinal);
            var supportedActions = new System.Collections.Generic.HashSet<string>(new[] {
                "add_party_character", "remove_party_character", "set_flag", "enter_ending", "play_dialogue", "force_battle", "random_battle"
            }, StringComparer.Ordinal);
            foreach (var contentEvent in data.events)
            {
                if (contentEvent == null) { messages.Add("空のイベントがあります。"); continue; }
                if (string.IsNullOrWhiteSpace(contentEvent.id)) messages.Add("イベントIDが空です。");
                if (!supportedTriggers.Contains(contentEvent.trigger ?? string.Empty)) messages.Add("未対応トリガー: " + contentEvent.id + " / " + contentEvent.trigger);
                if (contentEvent.actions == null || contentEvent.actions.Length == 0) { messages.Add("アクションがありません: " + contentEvent.id); continue; }
                foreach (var action in contentEvent.actions)
                {
                    if (action == null || !supportedActions.Contains(action.type ?? string.Empty)) { messages.Add("未対応アクション: " + contentEvent.id); continue; }
                    if ((action.type == "force_battle" || action.type == "random_battle") && action.battle == null)
                        messages.Add("戦闘設定がありません: " + contentEvent.id);
                    if (action.type == "add_party_character" && !ids.Contains(action.character_id ?? string.Empty))
                        messages.Add("仲間加入先のキャラクターIDが見つかりません: " + action.character_id);
                }
            }
            return messages.Count == 0 ? string.Empty : string.Join("\n", messages);
        }
    }
}
#endif
