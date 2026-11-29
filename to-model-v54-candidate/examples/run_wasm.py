from pathlib import Path
from to_model.runtime_contracts.wasm_bridge import Module, WasmBridge
root = Path(__file__).resolve().parent
bridge = WasmBridge({'add': Module(root/'add.wasm', '8c649a2843812195df7366d823b9db2eeb061e05746a9eb9ecbf9bd341087e53')})
print(bridge.execute((root/'wasm_request.json').read_text()))
