import unittest
from to_model.runtime_contracts.context import inspect_context, JudgmentLedger

class ContextTests(unittest.TestCase):
    def test_dream(self):
        h=inspect_context('夢の中で学校が100円になった')
        self.assertIn('reported_dream',h.candidates)
        self.assertFalse(h.store_as_fact)
    def test_aspiration(self): self.assertEqual(inspect_context('将来の夢はAI開発').candidates,('unknown',))
    def test_transition(self): self.assertEqual(inspect_context('夢の中で見たことを現実でも試したい').strategy,'review_real_world_intent')
    def test_fragment(self): self.assertEqual(inspect_context('夢、赤、学校、消える、500円').strategy,'clarify_or_abstain')
    def test_empty(self): self.assertEqual(inspect_context('…').strategy,'clarify_or_abstain')
    def test_mixed(self): self.assertIn('fiction',inspect_context('小説で夢の中を描く').candidates)
    def test_limit(self):
        with self.assertRaises(ValueError): inspect_context('a'*8001)
    def test_revision(self):
        l=JudgmentLedger(); l.consider('go.ai','conditional',['scope.api'])
        self.assertEqual(l.consider('go.ai','oppose',['scope.api'])['status'],'review_required')
        self.assertEqual(l.consider('go.ai','support',['scope.api'])['previous'],'conditional')
        self.assertTrue(l.consider('go.ai','support',['scope.server'],revision_reason='対象がAPIサーバーに限定された')['changed'])
    def test_reason_required(self):
        l=JudgmentLedger(); l.consider('go.ai','support',['a'])
        self.assertEqual(l.consider('go.ai','oppose',['b'])['status'],'review_required')
    def test_capacity(self):
        l=JudgmentLedger(1); l.consider('a','unknown')
        self.assertEqual(l.consider('b','support')['reason'],'LEDGER_FULL')
    def test_invalid(self):
        with self.assertRaises(ValueError): JudgmentLedger().consider('a','support','not a list')
