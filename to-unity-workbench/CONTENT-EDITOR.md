# キャラクター・地形・イベント編集機能

既存の `To Unity Workbench` に、Unityのゲーム用データをGUIで編集する独立タブ型エディターを追加しました。Python 3.10以上とTkinterのみで動き、追加パッケージは不要です。

## 起動

- Windows: `start-content-editor.bat` を実行
- Windows PowerShell: `py -3 content_editor.py`
- macOS / Linux: `python3 content_editor.py`
- サンプルデータを開いて起動: `py -3 content_editor.py --project examples/content-project.json`

編集後は **JSONを保存** で `to.unity.content.v1` 形式のJSONを書き出します。既存の `examples/history.json` や `examples/stages.json` とは別スキーマです。Unityへの適用は次段階の統合が必要で、現状はデータ作成・プレビューまでを行います。

## できること

- **キャラクター**: ID、名前、HP/MP/攻撃/防御/素早さを編集。モデル・画像、Animator、待機/歩行/攻撃クリップ名をアセット参照として保存します。プレビュー枠でモデルの指定状況を確認します。
- **地形・見た目**: マスをクリックして草地・道・水・壁をペイント。地形ごとのアセットと背景アセットを参照パスとして保持します。外部アセットをアプリに複製・改変せず、Unity側のパスを記録します。
- **イベント**: `interact`、`enter_area`、`use_item`、`use_skill`、`defeat_enemy`、`quest_condition`、`walk_steps` のトリガーと、仲間加入・エンディング遷移・強制戦闘・ランダム戦闘を編集します。ランダム戦闘は敵IDごとの重み付き候補、基礎確率、指定歩数ごとの上昇率、戦闘後の全回復を記録できます。
- **確率プレビュー**: 歩数を入力すると、その時点の1回の戦闘判定確率を表示します。確率は100%を上限とし、バトルを自動実行する機能ではありません。
- **JSONプレビュー**: 保存形式をGUI上で確認できます。イベントは任意コードではなく、READMEにあるような安全な命令データとして保存します。

アセット参照のパスは選択したPC上のパスです。別PCやUnityプロジェクトに渡す場合は、JSON内のパスをプロジェクト相対パス（例: `Assets/Characters/Kana.prefab`）に直してください。3DモデルやUnityのAnimationClipをこのTkinter画面で直接描画・再生する機能はありません。Unity実機プレビューはUnity Editor連携の次段階です。

サンプル: [`examples/content-project.json`](examples/content-project.json)
