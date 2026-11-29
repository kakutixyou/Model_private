import unittest
from dataclasses import replace
from to_model.distributed.worker_capability import WorkerCapability
from to_model.distributed.worker_selector import TaskRequirement, propose_assignments

class TestPlanner(unittest.TestCase):
    def setUp(self):
        self.w = WorkerCapability('a', frozenset({'json'}), 100, consent=True, external=False, allowed_operations=frozenset({'validate'}))
        self.t = TaskRequirement('t','validate',frozenset({'json'}),60)
    def choose(self,w=None,t=None):
        return propose_assignments([t or self.t],[w or self.w])[0].worker_id
    def test_local(self): self.assertEqual(self.choose(),'a')
    def test_consent(self): self.assertIsNone(self.choose(replace(self.w,consent=False)))
    def test_offline(self): self.assertIsNone(self.choose(replace(self.w,online=False)))
    def test_external_default(self): self.assertIsNone(self.choose(replace(self.w,external=True)))
    def test_external_public(self): self.assertEqual(self.choose(replace(self.w,external=True),replace(self.t,allow_external_worker=True,public_data=True)),'a')
    def test_private(self): self.assertIsNone(self.choose(replace(self.w,external=True),replace(self.t,allow_external_worker=True)))
    def test_memory(self): self.assertIsNone(self.choose(replace(self.w,available_memory_mb=59)))
    def test_operation(self): self.assertIsNone(self.choose(t=replace(self.t,operation='shell')))
    def test_capability(self): self.assertIsNone(self.choose(t=replace(self.t,capabilities=frozenset({'gpu'}))))
    def test_two_workers(self):
        r=propose_assignments([self.t,replace(self.t,task_id='u')],[self.w,replace(self.w,worker_id='b')],2)
        self.assertEqual({a.worker_id for a in r},{'a','b'})
    def test_memory_reserved(self):
        r=propose_assignments([self.t,replace(self.t,task_id='u')],[replace(self.w,available_slots=2)],2)
        self.assertIsNone(r[1].worker_id)
    def test_limit(self):
        r=propose_assignments([self.t,replace(self.t,task_id='u')],[self.w,replace(self.w,worker_id='b')],1)
        self.assertIsNone(r[1].worker_id)
    def test_bad_speed(self):
        with self.assertRaises(ValueError): replace(self.w,relative_speed=float('nan'))
    def test_duplicate(self):
        with self.assertRaises(ValueError): propose_assignments([self.t],[self.w,self.w])
    def test_json(self):
        self.assertEqual(WorkerCapability.from_dict({'worker_id':'b','capabilities':['json'],'available_memory_mb':20}).capabilities,frozenset({'json'}))
