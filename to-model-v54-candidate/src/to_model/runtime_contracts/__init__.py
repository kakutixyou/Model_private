"""Host-side contract prototype; no code execution or model training."""
from .core import Registry, Budget, Evidence, load_json, validate_app
from .context import VERSION, inspect_context, JudgmentLedger
from .integration import TurnGateway

from .native_bridge import NativeWasmBridge

from .support import local_support_reply, support_system_prompt
from .api_teaching import api_teaching_system_prompt
