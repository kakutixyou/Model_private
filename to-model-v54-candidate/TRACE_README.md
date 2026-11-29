# V48 candidate / runtime 0.7.0

Opt-in diagnostic persistence via `TO_LOG_DIR` or `NativeWasmBridge(..., log_dir=...)`.
Each call creates a unique trace ID and one JSONL file. The Go host writes JSONL to stderr; stdout remains the original response contract. Rust emits fixed phase markers, forwarded by Go after worker completion (timestamps reflect forwarding, not original Rust execution time). No raw prompts, inputs, outputs, file paths or exception messages are persisted by this bridge. Unknown event names and error codes are dropped. The log is diagnostic, not a tamper-proof audit record. If storage fails, execution continues and `last_log_available` is false. Logs are disabled by default for Python persistence. Standalone Go logs are always emitted to stderr when a trace ID can be generated.

PowerShell:
```
$env:TO_LOG_DIR = "$PWD/logs/traces"
$env:PYTHONPATH = "src"
python -m unittest discover -s tests -v
Get-ChildItem logs/traces -Filter *.jsonl | Sort-Object LastWriteTime -Descending
Get-Content logs/traces/<trace_id>.jsonl | ForEach-Object { $_ | ConvertFrom-Json } | Format-Table timestamp,component,event,status,error,elapsed_ms
```
For direct Go invocation, redirect stderr to a separate log file. On Render collect stderr with the platform logger, or configure persistent storage; on Cloudflare use a separate adapter and logging facility. Neither cloud deployment is included. Set retention externally (e.g. 14 days); no automatic rotation/cleanup yet. Restrict access to the log directory. Python/Go tests do not establish Rust runtime security. Rust toolchain unavailable here; Rust compilation and real Wasm execution remain unverified. V45 integration and Transformer training remain outstanding.
