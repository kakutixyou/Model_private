import unittest, json, hashlib, importlib.util, subprocess
from pathlib import Path
from unittest.mock import patch
from to_model.runtime_contracts.wasm_bridge import Module,WasmBridge

class BridgeTests(unittest.TestCase):
    def setUp(self):
        self.p=Path('examples/add.wasm')
        self.b=WasmBridge({'add':Module(self.p,hashlib.sha256(self.p.read_bytes()).hexdigest())})
        self.q=json.loads(Path('examples/wasm_request.json').read_text())
    def call(self): return self.b.execute(json.dumps(self.q))
    def test_unknown(self):
        self.q['input']['module_id']='other'; self.assertEqual(self.call()['error'],'MODULE_NOT_ALLOWED')
    def test_override(self):
        self.q['input']['path']='x'; self.assertEqual(self.call()['error'],'INVALID_INPUT')
    def test_bool(self):
        self.q['input']['a']=True; self.assertEqual(self.call()['error'],'INVALID_I32')
    def test_integrity(self):
        self.b.modules['add']=Module(self.p,'wrong'); self.assertEqual(self.call()['error'],'MODULE_INTEGRITY_FAILED')
    def test_timeout(self):
        with patch('subprocess.run',side_effect=subprocess.TimeoutExpired('worker',3)):
            self.assertEqual(self.call()['error'],'TIMEOUT')
    def test_repeat(self):
        self.call(); self.assertEqual(self.call()['error'],'REPEATED_ACTION')
    def test_missing_or_real(self):
        r=self.call()
        if importlib.util.find_spec('wasmtime') is None:
            self.assertEqual(r['error'],'RUNTIME_UNAVAILABLE')
        else:
            self.assertEqual(r['value'],42)
    def test_mock_success(self):
        with patch('subprocess.run',return_value=subprocess.CompletedProcess([],0,'{"status":"ok","value":42}','')):
            self.assertEqual(self.call()['value'],42)
