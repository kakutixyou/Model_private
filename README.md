# Model_private

特に「イベント」は汎用的な値ではなく、次のような安全な命令として扱います。

Text
Event
├─ Trigger
│  ├─ interact
│  ├─ enter_area
│  ├─ use_item
│  ├─ use_skill
│  ├─ defeat_enemy
│  └─ quest_condition
├─ Actions
│  ├─ add_party_character(character_id)
│  ├─ remove_party_character(character_id)
│  ├─ damage_area(center, shape, size)
│  ├─ grant_item(item_id, amount)
│  ├─ set_flag(flag_id, value)
│  ├─ teleport(scene_id, spawn_id)
│  ├─ play_dialogue(dialogue_id)
│  └─ enter_ending(ending_id)
└─ Conditions
   ├─ party_has(character_id)
   ├─ item_count(item_id, amount)
   ├─ flag_equals(flag_id, value)
   └─ all / any
処理の例は次の形になります。

JSON
{
  "id": "recruit_kana",
  "trigger": "use_skill",
  "skill_id": "bond_signal",
  "conditions": [
    {"type": "party_not_has", "character_id": "kana"}
  ],
  "actions": [
    {"type": "add_party_character", "character_id": "kana"},
    {"type": "play_dialogue", "dialogue_id": "kana_joined"},
    {"type": "set_flag", "flag_id": "kana_recruited", "value": true}
  ]
}
ユーザーには、上記のJSONを直接編集させるより、カード形式のUIで「技を選ぶ → 対象範囲を選ぶ → 結果を選ぶ → キャラクターを選ぶ」を順に選んでもらう形を推奨します。

まずは以下の最小機能から実装します。

キャラクター一覧・詳細・ステータス編集
アイテム一覧・詳細・効果設定
パーティ編成画面
イベントエディター
技エディター
シーンと配置オブジェクトの一覧
JSONによる保存・プレビュー
Unityへの適用
差分確認とロールバック
想定データ形式は次のようになります。

JSON
{
  "schema": "to.unity.content.v1",
  "project": {
    "title": "灯路のまち",
    "mode": "3d_vr",
    "starting_scene": "entry"
  },
  "characters": [
    {
      "id": "noika",
      "name": "ノイカ",
      "stats": {
        "hp": 120,
        "mp": 30,
        "attack": 18,
        "defense": 14,
        "speed": 11
      },
      "skills": ["light_slash"],
      "equipment": {
        "weapon": "lantern_blade"
      }
    }
  ],
  "items": [
    {
      "id": "light_fragment",
      "name": "光の欠片",
      "category": "quest",
      "description": "出口を開くための欠片。",
      "event_id": "open_exit"
    }
  ],
  "events": [
    {
      "id": "open_exit",
      "trigger": "item_used",
      "conditions": [
        {"type": "item_count_at_least", "item_id": "light_fragment", "amount": 3}
      ],
      "actions": [
        {"type": "set_flag", "flag_id": "exit_open", "value": true},
        {"type": "play_dialogue", "dialogue_id": "exit_opened"}
      ]
    }
  ]
}
