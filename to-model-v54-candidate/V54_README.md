# To-model V54 candidate

V53 のローカル解説エンジン（`to-model-local`）を拡張し、VC++・Go の処理フロー解析、元ファイル行番号（`start_line`）一致、エラー診断からの修正ヒント自動生成、`LocalIndex` 連携を追加した候補版です。

## V53 からの主な進化点

1. **VC++ / C・Go の処理フロー解析を追加**
   - **Go (`_go_flow`)**: `http.HandleFunc` / `GET`・`POST` ルート登録、`defer`、`if err != nil`、ゴルーチン起動（`go ...`）、`json.*` 呼び出しを行番号付きで追跡します。
   - **VC++ / C (`_cpp_flow`)**: `case WM_*:` の Win32 メッセージ分岐、`CreateWindow*` / `MessageBox*` などの Win32 API、`std::make_unique` / `std::make_shared`、`malloc` / `free`、`return 0;` を追跡します。
2. **`start_line` による元ファイル行番号の一致**
   - `build_multilang_explanation(..., start_line=...)` および `POST /api/vscode/explain-card` の `start_line` に対応しました。
   - `start_line` を渡すと `L42: ...` のように元ファイルの行番号で解説し、未指定時は従来通り `入力内L3: ...` で後方互換を維持します。
3. **エラー診断（`diagnostics`）に対する修正ヒントの自動提案**
   - 未定義変数、モジュール未検出、型不一致、構文エラー、未使用変数などを検知し、`detailed_explanation.diagnostic_advice` と `watchouts` に具体的な確認ポイントを自動追加します。
4. **単独サーバーでの `LocalIndex` 連携**
   - `examples/vscode_explainer/server.py` に `to_model.retrieval.LocalIndex` を接続し、単独起動時でも FastAPI / TSX / VC++ / Go の基本知識ヒントを自動で添えて返します。

## 既存の To 本体への組み込み方法

V53 と同じ手順でそのまま差し替え可能です。

1. `integrations/vscode/backend/api/services/vscode_code_explainer.py` を To 本体の `backend/api/services/vscode_code_explainer.py` に配置します。
2. PowerShell で `PYTHONPATH` に展開先の `src` を通して起動します。

   ```powershell
   $toModelSrc = 'C:\path\to\to-model-v54-candidate\src'
   $env:PYTHONPATH = "$toModelSrc;$env:PYTHONPATH"
   ```

3. 応答の `explanation.engine` は `to-model-local`、`explanation.engine_version` は `v54` になります。
