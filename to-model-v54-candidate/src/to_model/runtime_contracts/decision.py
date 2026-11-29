"""Validate model proposals; host owns evidence and execution authority."""
from dataclasses import dataclass
from typing import Callable
from .core import Evidence, ID, load_json, validate_app

@dataclass(frozen=True)
class Finding:
    state: Evidence
    source: str = ''

class DecisionGateway:
    """One gateway per turn. Providers are trusted host callbacks, not model code."""
    def __init__(self, *, evidence=None, wasm=None):
        self.evidence = dict(evidence or {})
        self.wasm = wasm

    def handle(self, raw: str) -> dict:
        def fail(code):
            return {'status':'failed','error':code,'fallback_allowed':False}
        try:
            p = load_json(raw)
            if not isinstance(p,dict) or set(p) != {'schema_version','action','payload'} or p['schema_version'] != '1.0':
                return fail('INVALID_PROPOSAL')
            action, data = p['action'], p['payload']
            if not isinstance(data,dict): return fail('INVALID_PAYLOAD')
            if action == 'reply':
                if set(data) != {'text','context'} or data['context'] not in ('reported_dream','fiction','hypothetical','real_report','unknown') or not isinstance(data['text'],str) or not 1 <= len(data['text']) <= 8000:
                    return fail('INVALID_REPLY')
                return {'status':'ok','type':'text','text':data['text'],'context':data['context'],'verified':False,'store_as_fact':False}
            if action == 'abstain':
                if set(data) != {'reason'} or data['reason'] not in ('unclear','insufficient_evidence','ambiguous'):
                    return fail('INVALID_REASON')
                return {'status':'ok','type':'abstention','reason':data['reason'],'store_as_fact':False}
            if action == 'check_existence':
                if set(data) != {'domain','target'} or not isinstance(data['domain'],str) or not ID.fullmatch(data['domain']) or not isinstance(data['target'],str) or not 1 <= len(data['target']) <= 256:
                    return fail('INVALID_QUERY')
                provider = self.evidence.get(data['domain'])
                finding = provider(data['target']) if provider else Finding(Evidence.UNKNOWN)
                if not isinstance(finding,Finding) or not isinstance(finding.state,Evidence) or not isinstance(finding.source,str): return fail('INVALID_EVIDENCE')
                if finding.state != Evidence.UNKNOWN and not finding.source.strip(): return fail('MISSING_SOURCE')
                return {'status':'ok','type':'evidence','state':finding.state.value,'source':finding.source,'target':data['target']}
            if action == 'app_preview':
                return {'status':'ok','type':'app_preview','spec':validate_app(data),'executed':False}
            if action == 'wasm_calculate':
                if self.wasm is None: return fail('RUNTIME_UNAVAILABLE')
                import json
                return self.wasm.execute(json.dumps({'schema_version':'1.0','capability':'wasm.calculate','input':data},allow_nan=False))
            return fail('ACTION_NOT_ALLOWED')
        except (ValueError,TypeError,KeyError,RecursionError): return fail('INVALID_PROPOSAL')

class Catalog:
    """Only mark absent when host explicitly supplies a complete reference catalog."""
    def __init__(self, entries, source: str, *, complete=False):
        if not source.strip(): raise ValueError('source required')
        self.entries = frozenset(entries)
        self.source = source
        self.complete = complete
    def __call__(self, target: str) -> Finding:
        state = Evidence.EXISTS if target in self.entries else Evidence.ABSENT if self.complete else Evidence.UNKNOWN
        return Finding(state,self.source)
