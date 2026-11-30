# To Unity Workbench のフォルダー構成

```text
to-unity-workbench/
├── app.py                         # テンプレート生成Workbench
├── content_editor.py              # キャラクター・地形・ゲームイベント編集
├── story_editor.py                # 会話ノード・選択肢・ストーリー編集
├── workbench_core/
│   ├── automation.py              # Unity向けソース生成・配置
│   ├── content.py                 # JSON検証、確率・重み計算
│   └── stages.py / history.py     # ステージ生成とイベント
├── unity-integration/
│   └── Runtime/
│       ├── ToContentRuntime.cs    # ID指定イベントとゲーム命令
│       └── ToStoryRuntime.cs      # 会話・選択肢ランタイム
├── examples/                      # コンテンツ・ストーリーサンプル
├── tests/                          # Python検証テスト
└── docs/                           # スキーマ・イベント設計
```

Python GUIとUnityランタイムは独立しており、Unity用C#を `Assets/ToUnityWorkbench/Runtime/` にコピーして利用します。
