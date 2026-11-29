import unittest, json
from unittest.mock import Mock, patch
from to_model.runtime_contracts.decision import DecisionGateway, Catalog, Finding
from to_model.runtime_contracts.core import Evidence, load_json

class DecisionTests(unittest.TestCase):
    def call(self, action, payload, gateway=None):
        return (gateway or DecisionGateway()).handle(json.dumps({'schema_version':'1.0','action':action,'payload':payload}))
    def test_dream(self):
        r=self.call('reply',{'text':'不思議な夢だね','context':'reported_dream'})
        self.assertFalse(r['store_as_fact']); self.assertFalse(r['verified'])
    def test_abstain(self): self.assertEqual(self.call('abstain',{'reason':'unclear'})['type'],'abstention')
    def test_unknown(self): self.assertEqual(self.call('check_existence',{'domain':'emoji','target':'seahorse'})['state'],'unknown')
    def test_partial(self):
        g=DecisionGateway(evidence={'emoji':Catalog(['fish'],'sample only')})
        self.assertEqual(self.call('check_existence',{'domain':'emoji','target':'seahorse'},g)['state'],'unknown')
    def test_complete(self):
        g=DecisionGateway(evidence={'test':Catalog(['a'],'complete fixture',complete=True)})
        self.assertEqual(self.call('check_existence',{'domain':'test','target':'b'},g)['state'],'absent')
        self.assertEqual(self.call('check_existence',{'domain':'test','target':'a'},g)['state'],'exists')
    def test_no_source(self):
        g=DecisionGateway(evidence={'test':lambda _: Finding(Evidence.ABSENT)})
        self.assertEqual(self.call('check_existence',{'domain':'test','target':'b'},g)['error'],'MISSING_SOURCE')
    def test_no_execution(self): self.assertEqual(self.call('shell',{})['error'],'ACTION_NOT_ALLOWED')
    def test_wasm_missing(self): self.assertEqual(self.call('wasm_calculate',{})['error'],'RUNTIME_UNAVAILABLE')
    def test_wasm_delegation(self):
        w=Mock(); w.execute.return_value={'status':'ok','value':42}
        self.assertEqual(self.call('wasm_calculate',{'module_id':'add','a':20,'b':22},DecisionGateway(wasm=w))['value'],42)
        self.assertEqual(json.loads(w.execute.call_args.args[0])['capability'],'wasm.calculate')
    def test_app(self):
        r=self.call('app_preview',{'schema_version':'1.0','title':'学習','fields':[{'id':'minutes','label':'分','type':'number'}]})
        self.assertFalse(r['executed'])
    def test_app_script(self): self.assertEqual(self.call('app_preview',{'script':'x'})['status'],'failed')
    def test_overflow(self):
        with self.assertRaises(ValueError): load_json('1e999')
    def test_duplicate(self): self.assertEqual(DecisionGateway().handle('{"action":1,"action":2}')['status'],'failed')
