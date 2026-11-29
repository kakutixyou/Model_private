# To-model V53 candidate

Ollamaを使わないVS Codeコード解説は [V53_README.md](V53_README.md) を参照してください。

今回のねぎらい・褒め方と音声APIの実行方法は [V52_README.md](V52_README.md) を参照してください。分散ワーカー選択は [V51.2_README.md](V51.2_README.md) に記載しています。

## To-model runtime contracts — stage 2
Python 3.10+。前回の runtime_contracts を収録し、wasm_bridge.py と wasm_worker.py を追加。既存のモデル重み・Handlerは変更しない。

## Windows PowerShell
展開先で実行:
```
$env:PYTHONPATH = 'src'
python -m pip install wasmtime
python -m unittest discover -s tests -v
python examples/run_wasm.py
```
期待値: status=ok, value=42。wasmtime 未導入時は RUNTIME_UNAVAILABLE。今回の環境には wasmtime がないので、実VM試験は未実施。依存のバージョン固定は実機試験後に行う。

## 統合
To本体が信頼済みモジュールID・固定SHA256を登録し、要求ごとに WasmBridge を作成。同一要求内の複数ステップでは同一インスタンスを利用する（Budget は要求単位、並行共有不可）。モデルのJSONは execute に渡す。戻り値は既存のレスポンス形式に変換する。任意のパス、ホスト関数、WASI、言語フォールバックは許可しない。計算ABIは calculate(i32,i32)->i32 のみ。i32加算はオーバーフロー時にラップする。

## 限界
信頼済みモジュールのローカル試作。Wasmメモリ制限はホストプロセス全体のメモリ制限ではない。外部の未知モジュールを実行する前にはOSレベルの隔離、依存更新、リソース制限、異常系実機試験が必要。既存Toとの統合・Transformer学習・Rust自作VM・Goサービスは未実施。

## Stage 3: model proposal gateway
`from to_model.runtime_contracts.decision import DecisionGateway, Catalog`

Pass a model-generated JSON string to `DecisionGateway.handle`. Supported actions: reply, abstain, check_existence, app_preview, wasm_calculate. Register evidence callbacks and WasmBridge only on the trusted host. Example: `{"schema_version":"1.0","action":"abstain","payload":{"reason":"unclear"}}`. A reply is not verified and must not be stored as fact. Context labels are model proposals, not validated semantic classifications. No automatic execution of generated source code. Catalog completeness and provenance must be established by the host; the tests use synthetic fixtures, not the Unicode catalog. Provider callbacks must be bounded by the host; this gateway does not enforce overall turn budgets or safety classification. Existing model inference and UI integration remain manual. Run tests from this directory with PYTHONPATH=src. Stage 3 fixes nonfinite JSON exponent handling and malformed worker response handling.

## Stage 4 / Runtime & Reasoning 0.4.0
`inspect_context(text)` returns conservative Japanese surface-cue candidates and a suggested conversational strategy, not a semantic or safety classification. It never authorizes execution or factual memory. Negation, quotation and implicit context can defeat these heuristics. `JudgmentLedger` is a bounded, in-memory, session-local helper; call `consider(topic, stance, basis, revision_reason=...)` with host-controlled canonical topic and verified basis IDs. A changed stance needs both a changed basis and a reason, otherwise review is required. This is not a truth verifier; a host must check evidence and allow corrections. No automatic persistence or cross-session sharing. Neither helper is wired to existing inference or DecisionGateway; integrate at the trusted orchestration layer. Existing Wasm limitations remain. No model weights changed.

## Stage 5 / 0.5.0 — V46 integration candidate

This is an additive extension, not a patch applied to the V45 repository.
The V44/V45 patches show an existing `/api/drafts` route and browser-side
preview, undo and autosave. Keep those implementations intact. Register a trusted
host callback `draft_handler(text, base)` that invokes the existing draft service
and returns its response dictionary. Do not implement a second draft renderer.
The integration demo uses a stand-in; no real V45 service is bundled.

`TurnGateway` is scoped to one user turn, and receives original user text and
the current draft from the host, not from model output. `draft_create` and
`draft_edit` require an empty payload. Existing draft responses are nested in
`result` and their own status must be checked before updating the UI. Wasm is
disabled unless the host explicitly authorizes it. Budget checks are admission
checks, not hard timeouts for arbitrary callbacks. Context hints are not safety
classifiers. No model weights are changed. No real V45 integration, browser,
or Wasmtime execution was tested in this release.

PowerShell: `$env:PYTHONPATH = 'src'`; then run
`python -m unittest discover -s tests -v` and
`python examples/integration_demo.py`.
