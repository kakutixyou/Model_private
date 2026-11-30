# キャラクター選択画面エディター

`ui/kart-character-editor.html` をブラウザーで開くか、`cd ui && npm run dev` の後に `/kart-character-editor.html` を開きます。`examples/kart-characters.json` を読み込んでサンプルを編集できます。各キャラクターのID・表示名・3Dモデル参照・選択画面画像・最高速度・加速・ハンドリング・ブースト・解放報酬ID・解説文を変更し、JSONを書き出せます。初期選択キャラクターの指定、追加、削除も可能です。

スキーマは `to.unity.kart.characters.v1`。画像とモデル参照は `Resources` からの相対パス（拡張子なし）です。報酬IDは `kart-project.json` の `rewards[].id` に一致させます。解放状態と選択中キャラクターはUnityゲーム側の保存/UIと接続してください。

Unity側の `ToKartCharacterSelect` はJSONカタログを読み込み、解放済み報酬IDを `SetOwnedRewards()` で受け取ります。選択後のデータは `Current` と `CharacterSelected` からゲーム固有のカートモデル・能力システムへ渡します。付属画面は動作確認用のIMGUI試作で、最終製品UIや永続セーブは含みません。
