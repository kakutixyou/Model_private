# Unity連携：コンテンツJSONの取り込みとイベント実行

コンテンツエディターの `to.unity.content.v1` JSONをUnityプロジェクトへ取り込み、ゲーム側のシステムへ安全に接続するための最小ランタイムです。

## Unityへ追加

1. `unity-integration/Runtime/ToContentRuntime.cs` をUnityプロジェクトの `Assets/ToUnityWorkbench/Runtime/` へコピーします。
2. `unity-integration/Editor/ToContentImporter.cs` を `Assets/ToUnityWorkbench/Editor/` へコピーします。Editorフォルダーがなければ作成してください。
3. Unityのコンパイル完了後、**Tools → To → Workbench → コンテンツJSONをUnityへ取り込む** を開きます。
4. JSONを選択して **検証してUnityへコピー** を押します。コピー先は `Assets/ToUnityWorkbench/Content/content-project.json` です。既存ファイルの置換は確認ダイアログが出ます。
5. シーン内のGameObjectに `ToContentRuntime` を追加し、取り込まれたJSON TextAssetを `Content Json` に割り当てます。

## ゲームへの接続

このランタイムは一般的なバトル・会話・エンディング処理を勝手に作り替えず、イベントを許可済みのデータ命令として実行します。ゲーム側の仲間・戦闘等の仕組みにコールバックを接続してください。

```csharp
using ToUnityWorkbench.Content;
using UnityEngine;

public sealed class GameContentHooks : MonoBehaviour
{
    [SerializeField] private ToContentRuntime content;

    private void OnEnable()
    {
        content.BattleRequested += StartBattle;
        content.EndingRequested += ShowEnding;
        content.FullHealRequested += HealParty;
    }

    private void OnDisable()
    {
        content.BattleRequested -= StartBattle;
        content.EndingRequested -= ShowEnding;
        content.FullHealRequested -= HealParty;
    }

    private void StartBattle(ContentBattleRequest request)
    {
        // 既存バトルシステムへ request.EnemyId を渡す。
        // バトル終了時は content.CompleteBattle(won) を必ず呼ぶ。
    }

    private void ShowEnding(string endingId) { /* ゲームのエンディングUIへ接続 */ }
    private void HealParty() { /* ゲーム内パーティ全員を全回復 */ }
}
```

プレイヤーの移動コードから `content.OnPlayerSteps(歩数)` を呼びます。`walk_steps` イベントは `first_step` 到達後に最初の確率判定を行い、その後 `step_interval` 歩ごとに再判定します。確率は `base_chance_percent + 判定回数 × step_increase_percent` で増加し、100%で上限になります。JSONの `first_step` を省略した場合は最初の判定も `step_interval` 歩後です。現行GUIは first_step を出力しないため、既定値を使います。

## 制限と安全性

- ランタイムは任意のコード・式・メソッド名をJSONから実行しません。未対応アクションは無視して警告します。未対応条件は安全側に倒してイベントを成立させません。
- 対応条件は `party_has`、`party_not_has`、`flag_equals`。未対応の条件型（例: アイテム数条件）はImporterでは現状詳細検証されず、実行時にイベント不成立になります。
- `BattleRequested`、`EndingRequested`、`FullHealRequested` はゲーム固有の既存システムに接続する必要があります。接続前に実際の戦闘、画面遷移、HP値を変更するものではありません。
- パーティID、フラグ、歩数進行はランタイムコンポーネントのメモリ内状態です。セーブデータへの永続化はゲーム側で実装してください。
- ImporterはJSONをAssetとしてコピーするだけで、外部アセットを自動配置したりシーンを変更し��りしません。UnityのPrefab/Animator参照によるキャラクター生成は次の段階です。

## 動作確認の手順

1. サンプル `examples/content-project.json` を取り込みます。
2. `ToContentRuntime` をシーンのGameObjectへ追加してTextAssetを設定します。
3. ゲーム側から `Trigger("use_skill")` を呼び、`Party` に `kana` が追加されることを確認します（サンプルの仲間加入条件は空なので、必要なら `party_not_has` 条件を追加してください）。
4. `OnPlayerSteps(10)` を複数回呼び、確率に応じて `BattleRequested` が通知されること、重みで敵IDが選ばれることを確認します。
5. `CompleteBattle(true)` を呼び、`heal_after_battle` が有効なイベントでだけ `FullHealRequested` が通知されることを確認します。

Unity Editorの実行テストはこの変更では行っていません。ターゲットプロジェクトでコンパイルし、既存のバトル・回復・エンディングにコールバックを接続して確認してください。
