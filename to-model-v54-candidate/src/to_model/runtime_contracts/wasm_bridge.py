"""Host-owned allowlist and bounded execution; no language fallback."""
from dataclasses import dataclass
from pathlib import Path
import hashlib
import json
import math
import subprocess
import sys
from time import monotonic
from .core import Budget, Registry, ID, load_json

@dataclass(frozen=True)
class Module:
    path: Path
    sha256: str

class WasmBridge:
    def __init__(self, modules: dict[str, Module], budget: Budget | None = None):
        self.modules = dict(modules)  # trusted host configuration only
        self.budget = budget or Budget()
        self.registry = Registry({'wasm.calculate': 'wasm'})

    def execute(self, raw: str) -> dict:
        def fail(code):
            return {'status':'failed','error':code,'fallback_allowed':False}
        try:
            req = load_json(raw)
            plan = self.registry.plan(req, {'wasm'})
            if plan['status'] != 'planned':
                return fail('CAPABILITY_UNAVAILABLE')
            args = req['input']
            if set(args) != {'module_id','a','b'}:
                return fail('INVALID_INPUT')
            name = args['module_id']
            if not isinstance(name,str) or not ID.fullmatch(name) or name not in self.modules:
                return fail('MODULE_NOT_ALLOWED')
            if any(type(args[k]) is not int or not -(2**31) <= args[k] < 2**31 for k in ('a','b')):
                return fail('INVALID_I32')
            module = self.modules[name]
            with module.path.open('rb') as f:
                data = f.read(1048577)
            if len(data)>1048576 or hashlib.sha256(data).hexdigest()!=module.sha256:
                return fail('MODULE_INTEGRITY_FAILED')
            fingerprint = json.dumps(args,sort_keys=True,separators=(',',':'))
            status = self.budget.admit(fingerprint)
            if status != 'OK': return fail(status)
            remaining = self.budget.timeout_seconds - (monotonic()-self.budget.started)
            if remaining <= 0: return fail('TIME_BUDGET_EXCEEDED')
            payload = json.dumps({'wasm':data.hex(),'a':args['a'],'b':args['b']})
            worker = Path(__file__).with_name('wasm_worker.py')
            proc = subprocess.run([sys.executable, '-I', str(worker)], input=payload,
                text=True, capture_output=True, timeout=min(3,remaining), check=False)
            if proc.returncode or len(proc.stdout)>4096: return fail('WORKER_FAILED')
            result = load_json(proc.stdout)
            if not isinstance(result, dict): return fail('WORKER_FAILED')
            if result.get('status') == 'ok' and type(result.get('value')) is int and -(2**31)<=result['value']<2**31:
                return {'status':'ok','value':result['value'],'runtime':'wasmtime','fallback_allowed':False}
            code = result.get('error')
            return fail(code if code in {'RUNTIME_UNAVAILABLE','EXECUTION_REJECTED'} else 'WORKER_FAILED')
        except subprocess.TimeoutExpired: return fail('TIMEOUT')
        except (ValueError, TypeError, KeyError, RecursionError): return fail('INVALID_REQUEST')
        except OSError: return fail('HOST_IO_ERROR')
