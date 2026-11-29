import unittest, subprocess
from unittest.mock import patch
from to_model.runtime_contracts.native_bridge import NativeWasmBridge
class NativeTests(unittest.TestCase):
    def test_success(self):
        b=NativeWasmBridge('host','manifest','worker')
        with patch('subprocess.run',return_value=subprocess.CompletedProcess([],0,'{"status":"ok","value":42,"runtime":"wasmtime-rust","fallback_allowed":false}','')) as run:
            self.assertEqual(b.execute('{}')['value'],42)
            self.assertEqual(b.execute('{}')['error'],'REPEATED_ACTION')
            self.assertEqual(run.call_count,1)
    def test_missing_no_fallback(self):
        with patch('subprocess.run',side_effect=FileNotFoundError):
            self.assertEqual(NativeWasmBridge('host','manifest','worker').execute('{}')['error'],'RUNTIME_UNAVAILABLE')
    def test_bad_result(self):
        with patch('subprocess.run',return_value=subprocess.CompletedProcess([],0,'{"status":"ok","value":42,"fallback_allowed":true}','')):
            self.assertEqual(NativeWasmBridge('host','manifest','worker').execute('{}')['error'],'HOST_FAILED')
