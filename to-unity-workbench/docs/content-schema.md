# コンテンツスキーマ

スキーマ名は `to.unity.content.v1` です。JSONは直接任意コードを含めません。

## イベントを後から呼び出す

イベントには一意な `id` を指定します。Unityランタイムでは、次のメソッドで呼び出します。

```csharp
runtime.TriggerEvent("recruit_kana");
```

Python側では次のように呼び出します。

```python
from workbench_core.content import find_event
find_event(project, "recruit_kana")
```

## 推奨フィールド

- `id`: 一意なイベントID
- `display_name`: エディターやボタンに表示する名前
- `trigger`: `manual` または既存トリガー
- `repeatable`: 繰り返し実行できるか
- `conditions`: 条件配件
- `actions`: 実行する許可済み命令

安全に呼び出せるトリガーは `interact`、`enter_area`、`use_item`、`use_skill`、`defeat_enemy`、`quest_condition`、`walk_steps`、`manual`です。

許可済みアクションは仲間加入・除外、アイテム付与、フラグ設定、移動、会話、エンディング、強制戦闘、ランダム戦闘です。

## 検証

保存前に `workbench_core.content.validate_project(project)` を使用し、重複ID、不明なキャラクター、未対応トリガー、戦闘候補の不備を検出します。
