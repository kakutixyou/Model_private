"""Host-owned policy, not a medical classifier or semantic safety filter."""
from dataclasses import dataclass
from pathlib import Path

ACTIONS = frozenset(('reply','abstain','check_existence','app_preview','wasm_calculate','draft_create','draft_edit'))

@dataclass(frozen=True)
class SafetyPolicy:
    max_input_chars: int = 8000
    review_domains: frozenset = frozenset(('medical',))
    allowed_actions: frozenset = ACTIONS

    @classmethod
    def from_file(cls, path):
        from to_model.runtime_contracts.core import load_json
        with Path(path).open('rb') as f:
            raw = f.read(65537)
        p = load_json(raw.decode('utf-8'))
        if not isinstance(p,dict) or set(p) != {'schema_version','max_input_chars','review_domains','allowed_actions'} or p['schema_version'] != '1.0':
            raise ValueError('INVALID_POLICY')
        if type(p['max_input_chars']) is not int or not 1 <= p['max_input_chars'] <= 8000:
            raise ValueError('INVALID_POLICY')
        for key in ('review_domains','allowed_actions'):
            if not isinstance(p[key],list) or any(not isinstance(x,str) or not x or len(x)>64 for x in p[key]):
                raise ValueError('INVALID_POLICY')
        if not set(p['allowed_actions']) <= ACTIONS or 'medical' not in p['review_domains']:
            raise ValueError('INVALID_POLICY')
        return cls(p['max_input_chars'],frozenset(p['review_domains']),frozenset(p['allowed_actions']))

    def check(self, text, action, *, domain='unknown'):
        if not isinstance(text,str) or len(text)>self.max_input_chars:
            return 'INVALID_INPUT'
        if not isinstance(action,str) or action not in self.allowed_actions:
            return 'ACTION_NOT_ALLOWED'
        if not isinstance(domain,str):
            return 'INVALID_INPUT'
        if domain in self.review_domains and action != 'abstain':
            return 'DOMAIN_REVIEW_REQUIRED'
        return None
