"""Opt-in local JSONL diagnostics. No prompts, payloads, paths or results."""
import json
import uuid
from datetime import datetime, timezone
from pathlib import Path

EVENTS = {'host.start','host.end','request.validated','module.verified','worker.start','worker.end', *('rust.'+x for x in ('input.validated','module.compiled','imports.checked','limits.configured','instance.created','execution.completed','execution.rejected'))}
ERRORS = {'DOMAIN_REVIEW_REQUIRED','ACTION_NOT_ALLOWED','INVALID_INPUT','EXECUTION_NOT_AUTHORIZED','INVALID_REQUEST','CAPABILITY_UNAVAILABLE','MODULE_NOT_ALLOWED','HOST_IO_ERROR','MODULE_INTEGRITY_FAILED','TIMEOUT','WORKER_FAILED','EXECUTION_REJECTED','INVALID_HOST_CONFIG','RUNTIME_UNAVAILABLE','HOST_FAILED','REPEATED_ACTION','STEP_BUDGET_EXCEEDED','TIME_BUDGET_EXCEEDED'}

class Trace:
    def __init__(self, directory):
        self.id = uuid.uuid4().hex
        self.directory = Path(directory) if directory else None
        self.available = True
    def write(self, component, event, **fields):
        if self.directory is None or not self.available: return
        record = {'timestamp':datetime.now(timezone.utc).isoformat(),'trace_id':self.id,'component':component,'event':event,**fields}
        try:
            self.directory.mkdir(parents=True,exist_ok=True)
            with (self.directory / (self.id+'.jsonl')).open('a',encoding='utf-8') as f:
                f.write(json.dumps(record,ensure_ascii=False)+'\n')
        except OSError:
            self.available = False
    def ingest(self, stderr):
        for line in (stderr or '')[:65536].splitlines()[:128]:
            try: r=json.loads(line)
            except (ValueError,TypeError): continue
            if not isinstance(r,dict) or r.get('trace_id')!=self.id or r.get('component')!='go-host': continue
            event=r.get('event')
            if not isinstance(event,str) or event not in EVENTS: continue
            fields={}
            if r.get('status') in ('ok','failed'): fields['status']=r['status']
            if isinstance(r.get('error'),str) and r['error'] in ERRORS: fields['error']=r['error']
            if type(r.get('elapsed_ms')) is int and 0<=r['elapsed_ms']<=86400000: fields['elapsed_ms']=r['elapsed_ms']
            self.write('go-host',event,**fields)
