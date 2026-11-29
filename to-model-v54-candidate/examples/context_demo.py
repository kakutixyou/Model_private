from to_model.runtime_contracts import inspect_context, JudgmentLedger, VERSION
print('Runtime version:', VERSION)
print(inspect_context('夢の中で見たことを現実でも試したい'))
ledger = JudgmentLedger()
print(ledger.consider('go.ai', 'conditional', ['scope.general']))
print(ledger.consider('go.ai', 'oppose', ['scope.general']))
print(ledger.consider('go.ai', 'support', ['scope.api'], revision_reason='対象をAPIサーバーに限定'))
