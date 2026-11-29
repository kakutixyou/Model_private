"""Demonstration with a stand-in for the existing V45 draft endpoint."""
import json
from to_model.runtime_contracts import TurnGateway

def existing_draft(text, base):
    # Replace with the existing /api/drafts handler at the host boundary.
    return {'status':'demo_only','instruction':text,'base':base}

turn = TurnGateway(draft_handler=existing_draft)
print(json.dumps(turn.handle('会場の本文を体育館に変更', json.dumps({
    'schema_version':'1.0','action':'draft_edit','payload':{}
}), current_draft={'kind':'document','title':'案内'}), ensure_ascii=False, indent=2))
