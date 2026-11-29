"""Host integration boundary. Reuse existing draft handler; never execute model text."""
import json
from copy import deepcopy
from .core import Budget, load_json
from .context import inspect_context
from .decision import DecisionGateway
from .support import local_support_reply
from to_model.safety import SafetyPolicy

class TurnGateway:
    def __init__(self, *, draft_handler=None, decision=None, budget=None, policy=None, trace=None):
        self.draft_handler = draft_handler
        self.decision = decision or DecisionGateway()
        self.budget = budget or Budget()
        self.policy = policy or SafetyPolicy()
        self.trace = trace

    def handle(self, text, raw=None, *, current_draft=None, allow_wasm=False,
               domain="unknown", support_style="warm"):
        result = self._handle(text, raw, current_draft=current_draft, allow_wasm=allow_wasm,
                              domain=domain, support_style=support_style)
        if self.trace is not None:
            from .trace import ERRORS
            error = result.get("error")
            fields = {"status": "ok" if result.get("status") == "ok" else "failed"}
            if isinstance(error,str) and error in ERRORS: fields["error"] = error
            self.trace.write("python-bridge", "decision.end", **fields)
        return result

    def _handle(self, text, raw, *, current_draft, allow_wasm, domain, support_style):
        def fail(code):
            return {'status': 'failed', 'error': code, 'fallback_allowed': False}
        try:
            hint = inspect_context(text)
            if raw is None:
                reply = local_support_reply(text, style=support_style)
                if reply is None:
                    return fail('MODEL_PROPOSAL_REQUIRED')
                raw = json.dumps({
                    'schema_version': '1.0',
                    'action': 'reply',
                    'payload': {'text': reply, 'context': 'unknown'},
                }, ensure_ascii=False)
            proposal = load_json(raw)
            if not isinstance(proposal, dict) or set(proposal) != {'schema_version','action','payload'} or proposal['schema_version'] != '1.0' or not isinstance(proposal['payload'],dict):
                return fail('INVALID_PROPOSAL')
            action = proposal['action']
            rejection = self.policy.check(text, action, domain=domain)
            if rejection: return fail(rejection)
            if action == 'wasm_calculate' and allow_wasm is not True:
                return fail('EXECUTION_NOT_AUTHORIZED')
            # Include trusted source text and base in fingerprint, not model-supplied replacements.
            fingerprint = json.dumps([text, proposal, current_draft if action == 'draft_edit' else None],sort_keys=True,allow_nan=False)
            admitted = self.budget.admit(fingerprint)
            if admitted != 'OK': return fail(admitted)
            if action in ('draft_create','draft_edit'):
                if proposal['payload']: return fail('INVALID_DRAFT_PAYLOAD')
                if action == 'draft_edit' and not isinstance(current_draft,dict): return fail('DRAFT_REQUIRED')
                if self.draft_handler is None: return fail('DRAFT_HANDLER_UNAVAILABLE')
                result = self.draft_handler(text, deepcopy(current_draft) if action == 'draft_edit' else None)
                if not isinstance(result,dict): return fail('INVALID_DRAFT_RESULT')
                return {'status':'ok','type':'draft_result','result':result,'store_as_fact':False}
            result = self.decision.handle(raw)
            if result.get('status') == 'ok':
                result = dict(result, context_hint={'candidates':list(hint.candidates),'strategy':hint.strategy}, store_as_fact=False)
            return result
        except (ValueError, TypeError, KeyError, RecursionError, AttributeError):
            return fail('INVALID_REQUEST_OR_PROVIDER_RESULT')
        except Exception:
            return fail('PROVIDER_FAILED')
