import json, tempfile, unittest, subprocess
from pathlib import Path
from unittest.mock import patch
from to_model.runtime_contracts.native_bridge import NativeWasmBridge
class TraceTests(unittest.TestCase):
    def test_persist_and_filter(self):
        with tempfile.TemporaryDirectory() as d:
            b=NativeWasmBridge('host','manifest','worker',log_dir=d)
            def run(*args,**kw):
                trace=kw['env']['TO_TRACE_ID']
                line={'trace_id':trace,'component':'go-host','event':'host.start','secret':'private'}
                return subprocess.CompletedProcess([],0,'{"status":"failed","error":"RUNTIME_UNAVAILABLE","fallback_allowed":false}',json.dumps(line)+'\n'+json.dumps({**line,'event':'private'}))
            with patch('subprocess.run',side_effect=run): b.execute('{}')
            raw=(Path(d)/(b.last_trace_id+'.jsonl')).read_text()
            rows=[json.loads(x) for x in raw.splitlines()]
            self.assertEqual([x['event'] for x in rows],['bridge.start','host.start','bridge.end'])
            self.assertNotIn('private',raw)
    def test_failure_is_logged(self):
        with tempfile.TemporaryDirectory() as d:
            b=NativeWasmBridge('host','manifest','worker',log_dir=d)
            with patch('subprocess.run',side_effect=FileNotFoundError): b.execute('{}')
            self.assertIn('RUNTIME_UNAVAILABLE',(Path(d)/(b.last_trace_id+'.jsonl')).read_text())
    def test_unwritable_directory(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'file'; p.write_text('x')
            b=NativeWasmBridge('host','manifest','worker',log_dir=p)
            with patch('subprocess.run',side_effect=FileNotFoundError): self.assertEqual(b.execute('{}')['error'],'RUNTIME_UNAVAILABLE')
            self.assertFalse(b.last_log_available)
