from dataclasses import dataclass, field
from enum import Enum
import json
import math
import re
from time import monotonic

ID = re.compile(r'^[a-z][a-z0-9_.-]{0,63}$')

def load_json(raw: str):
    if len(raw.encode('utf-8')) > 65536:
        raise ValueError('INPUT_TOO_LARGE')
    def pairs(items):
        result = {}
        for k, v in items:
            if k in result:
                raise ValueError('DUPLICATE_KEY')
            result[k] = v
        return result
    def invalid(value):
        raise ValueError('NONFINITE_NUMBER')
    def finite(value):
        number = float(value)
        if not math.isfinite(number): raise ValueError("NONFINITE_NUMBER")
        return number
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=invalid, parse_float=finite)

class Evidence(str, Enum):
    EXISTS = 'exists'
    ABSENT = 'absent'  # authoritative, sufficiently complete source only
    UNKNOWN = 'unknown'

@dataclass
class Budget:
    max_steps: int = 5
    timeout_seconds: float = 10
    steps: int = 0
    started: float = field(default_factory=monotonic)
    seen: set = field(default_factory=set)

    def admit(self, fingerprint: str):
        if monotonic() - self.started >= self.timeout_seconds:
            return 'TIME_BUDGET_EXCEEDED'
        if self.steps >= self.max_steps:
            return 'STEP_BUDGET_EXCEEDED'
        if fingerprint in self.seen:
            return 'REPEATED_ACTION'
        self.seen.add(fingerprint)
        self.steps += 1
        return 'OK'

class Registry:
    """Trusted host configuration only. Model output cannot register providers."""
    def __init__(self, providers):
        self.providers = dict(providers)

    def plan(self, request, available):
        if not isinstance(request, dict) or set(request) != {'schema_version','capability','input'}:
            raise ValueError('INVALID_REQUEST')
        if request['schema_version'] != '1.0' or not isinstance(request['input'], dict):
            raise ValueError('INVALID_REQUEST')
        cap = request['capability']
        if not isinstance(cap, str) or not ID.fullmatch(cap):
            raise ValueError('INVALID_CAPABILITY')
        provider = self.providers.get(cap)
        if provider is None or provider not in available:
            return {'status':'unavailable','fallback_allowed':False}
        return {'status':'planned','provider':provider,'fallback_allowed':False}


def validate_app(spec):
    """Minimal declarative form spec. No HTML, scripts or arbitrary actions."""
    if not isinstance(spec, dict) or set(spec) != {'schema_version','title','fields'} or spec['schema_version'] != '1.0':
        raise ValueError('INVALID_APP')
    if not isinstance(spec['title'], str) or not 1 <= len(spec['title']) <= 120:
        raise ValueError('INVALID_TITLE')
    fields = spec['fields']
    if not isinstance(fields, list) or not 1 <= len(fields) <= 50:
        raise ValueError('INVALID_FIELDS')
    seen = set()
    for f in fields:
        if not isinstance(f, dict) or set(f) != {'id','label','type'}:
            raise ValueError('INVALID_FIELD')
        if not isinstance(f['id'], str) or not ID.fullmatch(f['id']) or f['id'] in seen:
            raise ValueError('INVALID_FIELD_ID')
        if not isinstance(f['label'], str) or not 1 <= len(f['label']) <= 120 or f['type'] not in ('text','number','date','boolean'):
            raise ValueError('INVALID_FIELD')
        seen.add(f['id'])
    return spec
