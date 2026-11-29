# To の Unity ツール

`to-unity-template-automation-v1.0.zip` を導入したToに、このZIPの `backend/tools/unity/` を配置します。既存の `backend/api/services/unity_template_builder.py` を同じPythonプロセスから呼び出します。

| Toへの入力 | 戻るもの |
| --- | --- |
| `/unity list` または「Unityのテンプレート一覧」 | 利用できるテンプレート |
| `/unity preview shooter_vertical` または「Unityで縦シューティングの土台を作って」 | 生成するファイルの一覧とC#ソース |
| `/unity preview shooter_horizontal` | 横シューティングの土台 |
| `/unity preview kart_racer` | カートレースの土台 |
| `/unity preview slowlife_village` | スローライフの土台 |

## まず単体で確認

ToのプロジェクトルートでPowerShellから実行します。

```powershell
$env:PYTHONPATH = 'backend'
python -c "from tools.unity import UnityTool; r = UnityTool.handle_message('/unity preview shooter_vertical'); print(r['project_name']); print(*r['files'], sep=chr(10))"
```

HTTP経由の既存クライアントは、これまで通りUnity生成APIを使えます。このフォルダーでのプレビューはメモリ内の生成です。ファイル本文は `result["bundle"]["blueprint_files"]` にあります。

## チャットへの接続

添付の `GagTool` と同じ `can_fast_route(message, msg_lower, cache, context)` を用意しています。Toで高速ルートを登録する箇所から呼び、合致した場合は既存のHandler／ResponseBuilderを通して結果を表示します。

```python
from tools.unity import UnityTool

matched, reason = UnityTool.can_fast_route(message, msg_lower, cache, context)
if matched:
    result = UnityTool.handle_message(message)
    # result["files"] や result["templates"] を既存の画面形式に変換する。
```

ToolRegistryで関数を登録する構成なら、`unity_list_templates` に `UnityTool.list_templates`、`unity_preview_template` に `UnityTool.preview_template` を登録できます。後者の必須引数は `template_id` です。任意の `project_name` を指定すると、C#名前空間にも使うため英数字等を検証し、`To_` を付けて実際の名前として返します。

To本体のルート登録コードは添付に含まれていないため、接続箇所は上の例を参照してください。生成されたC#のUnity Editor内でのコンパイルと実行は、Unity側で確認してください。
