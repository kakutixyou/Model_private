# To-model V53 candidate

VS Code拡張 v0.5.0 のコード解説を、Ollamaなしで生成できます。拡張が送る `POST /api/vscode/explain-card` と「ざっくり」「詳しく」のレスポンス形式を使います。

## 既存のToで使う

1. ZIPを展開し、`integrations/vscode/backend/api/services/vscode_code_explainer.py` をTo本体の同じ相対パス `backend/api/services/vscode_code_explainer.py` に配置します。添付のv0.5.0の `routes_vscode.py` はこのファイルから解説関数を読み込みます。
2. To本体を起動するPythonから、展開した候補版の `src` を読み込めるようにします。PowerShellで本体と展開先のパスを設定し、そのセッションで普段の起動手順を実行します。

   ```powershell
   $toModelSrc = 'C:\path\to\to-model-v53-candidate\src'
   $env:PYTHONPATH = "$toModelSrc;$env:PYTHONPATH"
   ```

3. VS Code拡張でコードを選び `Ctrl+Alt+J` を押します。インスペクター `Ctrl+Alt+I` の解説ボタンからも同じAPIに届きます。添付版のルートでは既存のタスク適用と知識保存が使えます。実際に解説したエンジンは応答の `explanation.engine` に `to-model-local` と表示されます。

## 解説を単独で試す

候補版のルートディレクトリを開き、PowerShellで実行します。

```powershell
$env:PYTHONPATH = 'src'
python -m pip install fastapi uvicorn
python -m uvicorn examples.vscode_explainer.server:app --host 127.0.0.1 --port 8767
```

VS Code設定の `toExtension.apiBaseUrl` を `http://127.0.0.1:8767` にして、`examples/sound_api/server.py` または `SoundButton.tsx` で `Ctrl+Alt+J` を押します。この起動方法で利用できる拡張向けAPIは、接続確認とコード解説です。知識保存とタスク適用を使う場合は、既存のToへの組み込み手順を使います。

VS Code起動前にPowerShellから直接確認できます。

```powershell
$body = @{
  code = 'def greet(name): return f"Hello {name}"'
  language = 'python'
  filename = 'example.py'
} | ConvertTo-Json
$card = Invoke-RestMethod -Method Post `
  -Uri 'http://127.0.0.1:8767/api/vscode/explain-card' `
  -ContentType 'application/json' -Body $body
$card.explanation
```

## 解説する範囲

Pythonは標準ライブラリのASTで読み取り、選択断片は読める範囲で補います。C/C++、TS/TSX、JS/JSX、Goは構文ルールで主要な構造を確認します。専用ルールのない言語には一般的な構造説明を返します。API教材ではFastAPIのルート、TSXのイベントと `fetch()`、レスポンスの受け取りをコード内で追います。

「入力内L」はToに送られた範囲での行番号です。VS Codeの診断には元ファイルの行番号が付きます。別ファイルの実装や実行結果まではこの解説から確定できません。長い入力の解析は先頭60,000文字・各行先頭1,000文字までです。

## 確認した範囲

候補版のPythonテスト96件、添付のv0.5.0ルートと差し替えファイルの接続、Ollamaに接続できない状態での単独サーバーのHTTP応答を確認しました。テストを再実行する際に `fastapi` と `httpx` があればHTTPテストも実行されます。VS Codeの実機UIと、手元のTo本体全体での稼働は未確認です。
