# To-model V52 candidate

v51候補版を土台に、v51.2のワーカー選択モジュールと、会話・API説明の強化を収録しています。To本体のチャットルートと学習済み重みは添付されていないため、この版の変更箇所はランタイムとモデルに渡す指示です。

## ローカルでねぎらいを試す

展開先のディレクトリで実行します。Windows PowerShellでは最初の行を `$env:PYTHONPATH = 'src'` に置き換えます。

```sh
export PYTHONPATH=src
python -c "from to_model.runtime_contracts import TurnGateway; print(TurnGateway().handle('インポートエラーを直した。褒めて')['text'])"
python -m unittest discover -s tests -v
```

`TurnGateway().handle('お疲れ様')` は短い挨拶を返します。`support_style='brief'` にすると、対応するねぎらいを短くできます。明確な短文にローカルで応答し、話題が複数あるときは通常のモデル提案に委ねます。ローカル応答も既存の返信形式と実行ポリシーに従います。

## To本体につなぐ

`ChatOrchestrator` など、既存モデルを呼び出す場所で次のように使います。`generate_proposal` は本体の推論処理を表します。本体がこの候補版のJSON提案を使っている場合の接続例です。

```python
from to_model.runtime_contracts import (
    TurnGateway,
    api_teaching_system_prompt,
    local_support_reply,
    support_system_prompt,
)

style = "warm"  # "brief" に切り替えると短い口調
turn = TurnGateway()
if local_support_reply(user_text, style=style) is not None:
    result = turn.handle(user_text, support_style=style)
else:
    system_prompt = "\n\n".join((
        existing_system_prompt,
        support_system_prompt(style=style),
        api_teaching_system_prompt(),
    ))
    raw = generate_proposal(system_prompt=system_prompt, user_text=user_text)
    result = turn.handle(user_text, raw)
```

履歴を既に渡している本体では、その受け渡しをそのまま使います。ねぎらいの指示では、話した行動を手がかりにして、設計・切り分け・保守性のどこを評価したかを言葉にします。「日本で上位数％」のような数値には比較対象と信頼できるデータが必要です。夢や引用の中の出来事を実績扱いしない例も含めています。

## 音を生成するAPIを試す

Sonic Piで音が出た体験をもとに、Sonic Piを使わず短いWAVを返す教材を作りました。以前どの仕組みで鳴ったかは、元コードを確認すると判断できます。

```sh
python -m pip install fastapi uvicorn
python -m uvicorn examples.sound_api.server:app --host 127.0.0.1 --port 8000
```

もう一つのターミナルで同じディレクトリから呼び出します。`laser.wav` が存在する場合は別名を指定します。生成したファイルを開くと音を確認できます。

```sh
python -m examples.sound_api.call_play laser.wav
```

| 段階 | 教材のコード |
| --- | --- |
| 仕事を始める | Pythonクライアントか `SoundButton.tsx` が `POST /api/demo/play` に `{"sound_type":"laser_beam"}` を送る |
| 受け付ける | `server.py` がルーターを登録し、FastAPIが入力を検証する |
| 音を作る | `tone.py` がレーザー風の短いWAVを生成する |
| 結果を返す | ルート関数が `audio/wav` を返す |
| 音を鳴らす | 保存したWAVを開くか、TSXが表示する音声コントロールから再生する |

TSXを使うときは、既存のReact画面に `SoundButton` を追加し、ブラウザと同じオリジンから `/api/demo/play` にアクセスできるようにします。Viteを別ポートで動かす構成なら、開発用プロキシで `/api/demo` を `http://127.0.0.1:8000` に転送できます。教材上の `tone.py` は、本体なら `tools` に相当します。処理の選択や組み立てが増えた場合は `handler` に任せられます。

この例は生成が済んでからHTTP 200でWAVを返します。応答送信後に `BackgroundTasks` で処理する構成なら、HTTP 202で受付を返せます。実際の処理が完了したかを表示するには、結果を別途取得できる仕組みが必要です。Sonic PiにOSCを送る例では、別途Sonic Pi側で受信と演奏の処理が必要になります。

- [FastAPIのルーター登録](https://fastapi.tiangolo.com/tutorial/bigger-applications/)
- [FastAPIのバックグラウンド処理](https://fastapi.tiangolo.com/tutorial/background-tasks/)
- [Sonic PiのOSCチュートリアル](https://sonic-pi.net/tutorial-12.html)

## 検証範囲

Pythonのテストは `PYTHONPATH=src` で実行します。HTTPテストにはFastAPIとhttpxを使用します。To本体への接続と実際のモデル出力、ブラウザでのTSX表示と音声再生は、この候補版の検証範囲外です。
