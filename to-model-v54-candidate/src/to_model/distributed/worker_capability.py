from dataclasses import dataclass, field
from math import isfinite

@dataclass(frozen=True)
class WorkerCapability:
    worker_id: str
    capabilities: frozenset[str]
    available_memory_mb: int
    relative_speed: float = 1.0
    available_slots: int = 1
    online: bool = True
    consent: bool = False
    external: bool = True
    allowed_operations: frozenset[str] = field(default_factory=frozenset)

    def __post_init__(self):
        if not self.worker_id or not isfinite(self.relative_speed) or self.relative_speed <= 0:
            raise ValueError('Invalid worker identity or speed')
        if type(self.available_memory_mb) is not int or self.available_memory_mb < 0 or type(self.available_slots) is not int or self.available_slots < 0:
            raise ValueError('Invalid resource limits')
        if any(type(x) is not bool for x in (self.online, self.consent, self.external)):
            raise ValueError('Invalid worker flags')

    @classmethod
    def from_dict(cls, data):
        data = dict(data)
        for key in ('capabilities', 'allowed_operations'):
            if key in data:
                if not isinstance(data[key], list) or any(not isinstance(x, str) or not x for x in data[key]):
                    raise ValueError(f'Invalid {key}')
                data[key] = frozenset(data[key])
        return cls(**data)
