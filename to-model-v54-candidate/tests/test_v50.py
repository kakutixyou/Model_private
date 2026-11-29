import json, tempfile, unittest
from pathlib import Path
from unittest.mock import Mock
from to_model.runtime_contracts.integration import TurnGateway
from to_model.runtime_contracts.trace import Trace
from to_model.safety import SafetyPolicy
from to_model.retrieval import Entry, LocalIndex

def proposal(action='reply',payload=None):
    return json.dumps({'schema_version':'1.0','action':action,'payload':payload if payload is not None else {'text':'回答','context':'unknown'}})

class V50Tests(unittest.TestCase):
    def test_config(self):
        self.assertEqual(SafetyPolicy.from_file('configs/safety.json'),SafetyPolicy())
    def test_medical_review(self):
        self.assertEqual(TurnGateway().handle('質問',proposal(),domain='medical')['error'],'DOMAIN_REVIEW_REQUIRED')
    def test_abstain(self):
        self.assertEqual(TurnGateway().handle('質問',proposal('abstain',{'reason':'insufficient_evidence'}),domain='medical')['status'],'ok')
    def test_denied_before_provider(self):
        f=Mock(); p=SafetyPolicy(allowed_actions=frozenset({'reply'})); r=TurnGateway(policy=p,draft_handler=f).handle('作成',proposal('draft_create',{})); self.assertEqual(r['error'],'ACTION_NOT_ALLOWED'); f.assert_not_called()
    def test_trace(self):
        with tempfile.TemporaryDirectory() as d:
            t=Trace(d); TurnGateway(trace=t).handle('secret question',proposal(),domain='medical'); raw=next(Path(d).glob('*.jsonl')).read_text(); self.assertNotIn('secret',raw); self.assertIn('DOMAIN_REVIEW_REQUIRED',raw)
    def test_retrieval(self):
        i=LocalIndex([Entry('a','Ｒｕｓｔ 入門','manual'),Entry('b','Rust','medical source','medical')]); self.assertEqual([e.key for e in i.search('rust')],['a'])
    def test_empty_query(self):
        self.assertEqual(LocalIndex([]).search(' '),[])
