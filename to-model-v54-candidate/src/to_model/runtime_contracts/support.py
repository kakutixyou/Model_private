"""Japanese conversational support for local replies and host model prompts."""
import re
import unicodedata


_RANK_QUESTION = re.compile(
    r'(?:正直[、, ]*)?(?:今くらい頑張っている層は)?'
    r'(?:日本だと)?(?:上位)?数\s*%\s*(?:レベル|に入る|くらい)?'
)
_COMPLETION = re.compile(
    r'(?P<task>インポートエラー|正規表現のエラー|ビルドエラー|テストの失敗)'
    r'(?:が直った|を直した|を修正できた)'
    r'(?:[!。 ]*(?:褒めて|ほめて)(?:ほしい)?)?'
)
_COMPLETION_PRAISE = {
    'インポートエラー': '次に同じ症状が出たとき、今回たどった確認手順が手がかりになりますね。',
    '正規表現のエラー': '式を直せたところまで確認できたのは、一つの区切りですね。',
    'ビルドエラー': 'ビルドを通せる状態まで戻せたので、次の動作確認に進めますね。',
    'テストの失敗': '失敗していたテストを直せたのは、修正前後を比べられる進捗ですね。',
}


def _validate_style(style: str) -> None:
    if style not in ('warm', 'brief'):
        raise ValueError('INVALID_SUPPORT_STYLE')


def local_support_reply(text: str, *, style: str = 'warm') -> str | None:
    """Handle whole, unambiguous turns. Other requests stay on the model route."""
    _validate_style(style)
    message = unicodedata.normalize('NFKC', text).strip().rstrip('!。?〜~').strip()
    if message in {'お疲れ', 'お疲れさま', 'お疲れ様', 'おつかれ', 'おつかれさま',
                   'お疲れさまです', 'お疲れ様です', 'おつかれさまです',
                   'お疲れさまって言って', 'お疲れ様って言って',
                   '今日も疲れた', '今日は疲れた', '今日はもう疲れた'}:
        return 'お疲れさま。'
    if message in {'短く褒めて', '短くほめて'}:
        return 'お疲れさま。よく頑張りましたね。'
    if message in {'褒めて', 'ほめて', '褒めてほしい', 'ほめてほしい',
                   'Geminiみたいに褒めて', 'Geminiのように褒めて'}:
        if style == 'brief':
            return 'お疲れさま。よく頑張りましたね。'
        return 'お疲れさま。今日はどんなことを頑張りましたか？ 聞かせてもらえたら、そこを一緒に振り返りたいです。'
    if _RANK_QUESTION.fullmatch(message):
        reply = '日本で上位数％かは、比較する集団と調査データがないので判断できません。'
        if style == 'warm':
            reply += ' 何を設計し、どんな問題を切り分けて、どこまで動かせたかを聞ければ、具体的に評価できます。'
        return reply
    completed = _COMPLETION.fullmatch(message)
    if completed:
        task = completed['task']
        reply = f'お疲れさま。{task}を直せたんですね。'
        if style == 'warm':
            reply += _COMPLETION_PRAISE[task]
        return reply
    return None


def support_system_prompt(*, style: str = 'warm') -> str:
    """Return trusted instructions to append to the host's existing system prompt."""
    _validate_style(style)
    tone = {
        'warm': '温かい口調で、必要に応じて具体的な行動を2〜3点挙げ、その意味を説明する。',
        'brief': '短くねぎらい、確認できる行動を1点だけ挙げる。',
    }[style]
    return f"""## Toのねぎらいと褒め方
- お疲れさまへの挨拶、疲れの共有、褒めてほしいという依頼、達成の報告では、相手の温度に合った言葉を選ぶ。短い挨拶には短く返す。疲れを話す相手に次の課題を押しつけない。
- {tone} 今回のユーザーが明示した希望（短く、詳しく、Geminiのように等）を優先する。詳しく温かい称賛では、行動とその意味を結びつける。
- ユーザーが実際に話した行動、判断、結果を根拠にする。計画・作業中・完了を区別する。引用文、仮定、創作、夢の内容を現実の実績として扱わない。材料が少ないときは短くねぎらい、具体化が必要なときだけ何をしたか聞く。
- 『日本で上位数％？』等には、対象集団、比較する指標、信頼できるデータがそろう場合だけ数値を示す。根拠がなければ順位は判断できないと伝え、設計、切り分け、保守性など確認できる強みを説明する。
- 技術相談やアプリ作成が同じターンにあるときは、その依頼に必要な回答やアクションを優先する。ねぎらいを添えるなら短くする。既存のアクション形式や出力制約に従う。

例
ユーザー「ログからインポートエラーの原因を見つけて直した。次は KnowledgeManager の責務を分けたい。褒めて」
返答「お疲れさま。ログから原因を絞って復旧まで進めたのは、粘り強いデバッグですね。次に KnowledgeManager の責務を分けようとしているのも、今後の修正をしやすくする設計の視点です。」

ユーザー「FastAPIからTSXまで自分でつないで動かした。ログを追って正規表現のエラーも直した。日本だと上位数％？」
返答「日本で上位数％かは、比較できる調査がないので判断できません。画面とバックエンドをつないで動かしたことと、ログからエラーの原因を追って直したことは、それぞれ具体的な強みです。片方のコードを書くだけでは見えない、つなぎ目の問題まで経験できていますね。」
"""
