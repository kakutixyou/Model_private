import json, unittest
from unittest.mock import Mock
from to_model.runtime_contracts.integration import TurnGateway
from to_model.runtime_contracts.core import Budget
from to_model.runtime_contracts.decision import DecisionGateway

def req(action, payload=None):
    return json.dumps({'schema_version':'1.0','action':action,'payload':payload or {}})

class IntegrationTests(unittest.TestCase):
    def test_edit_reuses_host(self):
        base={'title':'old'}
        def edit(text, draft):
            draft['title']='new'; return {'brief':draft,'change':{'before':'old','after':'new'}}
        r=TurnGateway(draft_handler=edit).handle('変更',req('draft_edit'),current_draft=base)
        self.assertEqual(r['result']['brief']['title'],'new'); self.assertEqual(base['title'],'old')
    def test_create(self):
        f=Mock(return_value={'files':{}}); TurnGateway(draft_handler=f).handle('作成',req('draft_create')); f.assert_called_once_with('作成',None)
    def test_injected_base(self):
        f=Mock(); r=TurnGateway(draft_handler=f).handle('変更',req('draft_edit',{'base':{}}),current_draft={}); self.assertEqual(r['error'],'INVALID_DRAFT_PAYLOAD'); f.assert_not_called()
    def test_missing_base(self): self.assertEqual(TurnGateway().handle('変更',req('draft_edit'))['error'],'DRAFT_REQUIRED')
    def test_missing_handler(self): self.assertEqual(TurnGateway().handle('作成',req('draft_create'))['error'],'DRAFT_HANDLER_UNAVAILABLE')
    def test_wasm_denied(self):
        w=Mock(); g=TurnGateway(decision=DecisionGateway(wasm=w)); self.assertEqual(g.handle('計算',req('wasm_calculate'))['error'],'EXECUTION_NOT_AUTHORIZED'); w.execute.assert_not_called()
    def test_repeat(self):
        g=TurnGateway(); p=req('abstain',{'reason':'unclear'}); g.handle('?',p); self.assertEqual(g.handle('?',p)['error'],'REPEATED_ACTION')
    def test_budget(self):
        g=TurnGateway(budget=Budget(max_steps=1)); p=req('abstain',{'reason':'unclear'}); g.handle('a',p); self.assertEqual(g.handle('b',p)['error'],'STEP_BUDGET_EXCEEDED')
    def test_context(self):
        r=TurnGateway().handle('夢の中で走った',req('reply',{'text':'そうなんだ','context':'real_report'})); self.assertIn('reported_dream',r['context_hint']['candidates']); self.assertFalse(r['store_as_fact'])
    def test_provider_error(self):
        f=Mock(side_effect=RuntimeError()); self.assertEqual(TurnGateway(draft_handler=f).handle('作成',req('draft_create'))['error'],'PROVIDER_FAILED')
