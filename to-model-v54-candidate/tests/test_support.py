import json
import unittest
from unittest.mock import Mock

from to_model.runtime_contracts import (
    TurnGateway,
    api_teaching_system_prompt,
    local_support_reply,
    support_system_prompt,
)


def proposal(action, payload):
    return json.dumps({'schema_version': '1.0', 'action': action, 'payload': payload})


class SupportTests(unittest.TestCase):
    def test_greeting_uses_normal_reply_contract(self):
        result = TurnGateway().handle('お疲れ様！')
        self.assertEqual(result['text'], 'お疲れさま。')
        self.assertEqual(result['type'], 'text')
        self.assertFalse(result['store_as_fact'])

    def test_warm_praise_builds_on_reported_fix(self):
        warm = TurnGateway().handle('インポートエラーを直した。褒めて')
        brief = TurnGateway().handle('インポートエラーを直した', support_style='brief')
        self.assertIn('インポートエラーを直せた', warm['text'])
        self.assertIn('確認手順', warm['text'])
        self.assertLess(len(brief['text']), len(warm['text']))

    def test_rank_does_not_invent_a_percentile(self):
        result = TurnGateway().handle('正直、今くらい頑張っている層は日本だと数％レベル？')
        self.assertIn('判断できません', result['text'])
        self.assertIn('切り分け', result['text'])

    def test_local_match_leaves_other_turns_to_the_model(self):
        for text in (
            'お疲れ様。Reactでアプリを作って',
            '夢の中でインポートエラーを直した',
            'インポートエラーを直したというセリフを書いて',
            'インポートエラーを直したわけではない',
            'Sonic Piを起動せずに音が出た。APIを呼ぶTSXを書いて',
        ):
            with self.subTest(text=text):
                self.assertIsNone(local_support_reply(text))
                self.assertEqual(TurnGateway().handle(text)['error'], 'MODEL_PROPOSAL_REQUIRED')

    def test_mixed_request_reaches_existing_draft_callback(self):
        handler = Mock(return_value={'status': 'ok'})
        text = 'お疲れ様。Reactで音声アプリを作って'
        result = TurnGateway(draft_handler=handler).handle(text, proposal('draft_create', {}))
        self.assertEqual(result['type'], 'draft_result')
        handler.assert_called_once_with(text, None)

    def test_local_reply_submits_to_policy(self):
        result = TurnGateway().handle('お疲れ様', domain='medical')
        self.assertEqual(result['error'], 'DOMAIN_REVIEW_REQUIRED')

    def test_prompts_include_guardrails_for_grounding(self):
        self.assertIn('対象集団', support_system_prompt())
        self.assertIn('確認できる行動を1点', support_system_prompt(style='brief'))
        lesson = api_teaching_system_prompt()
        for cue in ('POST /api/demo/play', 'audio/wav', 'blob()', '202 Accepted', '元コード'):
            self.assertIn(cue, lesson)
