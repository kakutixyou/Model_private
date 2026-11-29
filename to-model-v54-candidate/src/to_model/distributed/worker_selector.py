from dataclasses import dataclass
from math import isfinite
from .worker_capability import WorkerCapability

@dataclass(frozen=True)
class TaskRequirement:
    task_id: str
    operation: str
    capabilities: frozenset[str] = frozenset()
    memory_mb: int = 0
    estimated_cost: float = 1.0
    allow_external_worker: bool = False
    public_data: bool = False

    def __post_init__(self):
        if not self.task_id or not self.operation or not isfinite(self.estimated_cost) or self.estimated_cost <= 0:
            raise ValueError('Invalid task')
        if type(self.memory_mb) is not int or self.memory_mb < 0:
            raise ValueError('Invalid memory')
        if type(self.allow_external_worker) is not bool or type(self.public_data) is not bool:
            raise ValueError('Invalid policy flags')

@dataclass(frozen=True)
class Assignment:
    task_id: str
    worker_id: str | None
    estimated_seconds: float | None
    reason: str


def propose_assignments(tasks: list[TaskRequirement], workers: list[WorkerCapability], max_parallel_workers: int = 1) -> list[Assignment]:
    """Plan one batch of ready tasks only. Never dispatch or reserve resources."""
    if type(max_parallel_workers) is not int or max_parallel_workers < 1:
        raise ValueError('Invalid parallel limit')
    if len({w.worker_id for w in workers}) != len(workers) or len({t.task_id for t in tasks}) != len(tasks):
        raise ValueError('Duplicate IDs')
    slots = {w.worker_id: w.available_slots for w in workers}
    memory = {w.worker_id: w.available_memory_mb for w in workers}
    active = set()
    result = []
    for task in sorted(tasks, key=lambda t: (-t.estimated_cost, t.task_id)):
        candidates = [w for w in workers if w.online and w.consent and slots[w.worker_id] > 0
                      and memory[w.worker_id] >= task.memory_mb
                      and task.capabilities <= w.capabilities
                      and task.operation in w.allowed_operations
                      and (not w.external or (task.allow_external_worker and task.public_data))
                      and (w.worker_id in active or len(active) < max_parallel_workers)]
        if not candidates:
            result.append(Assignment(task.task_id, None, None, 'No eligible capacity in this batch'))
            continue
        # Prefer an unused worker over assigning more simultaneous work to an occupied one.
        w = min(candidates, key=lambda w: (w.available_slots-slots[w.worker_id], task.estimated_cost/w.relative_speed, w.worker_id))
        slots[w.worker_id] -= 1
        memory[w.worker_id] -= task.memory_mb
        active.add(w.worker_id)
        result.append(Assignment(task.task_id, w.worker_id, task.estimated_cost/w.relative_speed, 'Eligible worker; estimated only'))
    return result
