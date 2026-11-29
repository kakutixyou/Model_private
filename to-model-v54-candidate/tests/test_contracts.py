import unittest
from to_model.runtime_contracts import Registry, Budget, Evidence, load_json, validate_app

class Tests(unittest.TestCase):
    def test_duplicate(self):
        with self.assertRaises(ValueError): load_json('{"a":1,"a":2}')
    def test_nan(self):
        with self.assertRaises(ValueError): load_json('{"a":NaN}')
    def test_size(self):
        with self.assertRaises(ValueError): load_json(' '*65537)
    def test_missing_runtime(self):
        r=Registry({'wasm.execute':'rust'})
        q={'schema_version':'1.0','capability':'wasm.execute','input':{}}
        self.assertEqual(r.plan(q, {'python'}), {'status':'unavailable','fallback_allowed':False})
        self.assertEqual(r.plan(q, {'rust'})['status'],'planned')
    def test_override(self):
        with self.assertRaises(ValueError): Registry({}).plan({'provider':'python'},set())
    def test_repeat(self):
        b=Budget(); self.assertEqual(b.admit('a'),'OK'); self.assertEqual(b.admit('a'),'REPEATED_ACTION')
    def test_budget(self):
        b=Budget(max_steps=1); b.admit('a'); self.assertEqual(b.admit('b'),'STEP_BUDGET_EXCEEDED')
    def test_timeout(self):
        self.assertEqual(Budget(timeout_seconds=0).admit('a'),'TIME_BUDGET_EXCEEDED')
    def test_app(self):
        with open('examples/app.json',encoding='utf8') as f: spec=load_json(f.read())
        self.assertEqual(validate_app(spec),spec)
        spec['fields'].append(spec['fields'][0]); self.assertRaises(ValueError,validate_app,spec)
    def test_script(self):
        self.assertRaises(ValueError,validate_app,{'schema_version':'1.0','title':'x','fields':[{'id':'x','label':'x','type':'script'}]})
    def test_unknown(self):
        self.assertNotEqual(Evidence.UNKNOWN,Evidence.ABSENT)
