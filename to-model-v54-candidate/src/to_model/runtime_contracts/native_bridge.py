"""Thin transport only; Go owns validation, allowlist and execution."""
import json
import os
from time import monotonic
from .trace import Trace, ERRORS
from pathlib import Path
import subprocess
from .core import Budget, load_json

class NativeWasmBridge:
    def __init__(self, host, manifest, worker, budget=None, log_dir=None):
        self.command = [str(Path(p).resolve()) for p in (host, manifest, worker)]
        self.budget = budget or Budget()
        self.log_dir = log_dir if log_dir is not None else os.getenv("TO_LOG_DIR")
        self.last_trace_id = None
        self.last_log_available = True

    def execute(self, raw):
        trace = Trace(self.log_dir)
        self.last_trace_id = trace.id
        start = monotonic()
        trace.write("python-bridge","bridge.start")
        result = self._execute(raw, trace)
        error = result.get("error")
        trace.write("python-bridge","bridge.end",status=result["status"],error=error if error in ERRORS else None,elapsed_ms=int((monotonic()-start)*1000))
        self.last_log_available = trace.available
        return result

    def _execute(self, raw, trace):
        def fail(code):
            return {'status':'failed','error':code,'fallback_allowed':False}
        try:
            fingerprint = json.dumps(load_json(raw),sort_keys=True,allow_nan=False)
            status = self.budget.admit(fingerprint)
            if status != 'OK': return fail(status)
            remaining = self.budget.timeout_seconds - (monotonic()-self.budget.started)
            if remaining <= 0: return fail('TIME_BUDGET_EXCEEDED')
            # Go owns the worker deadline. Do not kill the host before it can reap its worker.
            if remaining < 4: return fail('TIME_BUDGET_EXCEEDED')
            p = subprocess.run(self.command,input=raw,text=True,encoding='utf-8',capture_output=True,timeout=4,check=False,env={**os.environ,"TO_TRACE_ID":trace.id})
            trace.ingest(p.stderr)
            if p.returncode or len(p.stdout)>4096: return fail('HOST_FAILED')
            r = load_json(p.stdout)
            if not isinstance(r,dict) or r.get('fallback_allowed') is not False: return fail('HOST_FAILED')
            if r.get('status')=='ok' and set(r)=={'status','value','runtime','fallback_allowed'} and type(r['value']) is int and -(2**31)<=r['value']<2**31 and r['runtime']=='wasmtime-rust': return r
            if r.get('status')=='failed' and set(r)=={'status','error','fallback_allowed'} and isinstance(r['error'],str): return r
            return fail('HOST_FAILED')
        except FileNotFoundError: return fail('RUNTIME_UNAVAILABLE')
        except subprocess.TimeoutExpired as e:
            trace.ingest(e.stderr.decode("utf-8",errors="replace") if isinstance(e.stderr,bytes) else e.stderr)
            return fail('TIMEOUT')
        except OSError: return fail('HOST_IO_ERROR')
        except (ValueError,TypeError,RecursionError): return fail('INVALID_REQUEST')
