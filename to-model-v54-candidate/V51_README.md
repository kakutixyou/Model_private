# To-model V51 candidate / Runtime 0.10.0
V50 extension only; not the full V45 repository or neural checkpoint. No cloud calls, OAuth, deployments or live updates are performed. Go owns the export/plan operation; Python/Rust are not required for it.

## Run (PowerShell, from this directory)
```powershell
cd native/go-host
go build -o to-host.exe .
cd ../..
New-Item -ItemType Directory -Force logs/traces | Out-Null
$env:TO_TRACE_ID = [guid]::NewGuid().ToString('N')
Get-Content -Raw -Encoding UTF8 examples/gas/request.json | .\native\go-host\to-host.exe gas 2> "logs/traces/$env:TO_TRACE_ID.jsonl"
.\native\go-host\to-host.exe trace -dir logs/traces
```
Windows PowerShell 5.1 native pipeline encoding can corrupt Japanese and stderr redirection can wrap records; use PowerShell 7.4+ or direct byte redirection from cmd/bash. Keep plan output private; it contains source code, unlike logs.

## Try the generated application
Use a **new test spreadsheet**. Open Extensions > Apps Script. Copy `examples/gas/ToRecords.gs` into a new script file. In project settings enable manifest display, then use the supplied `appsscript.json` for this new project only. Save, run `toSetup` once, authorize, then run `toOpenForm` to display the sidebar in the spreadsheet. Submit a test row. Columns use stable IDs, dates are stored as text, presence is boolean. This is an append-only form: no attendance uniqueness, lookup, editing, deletion, or authentication beyond the spreadsheet's own access. Do not use real student data until access and retention have been reviewed. No public web app deployment is needed. The generated form has not been run on Google infrastructure.

## Safe update preparation (offline)
`gas` accepts `{spec, existing?: {files:[{name,type,source}]}, expected_digest?: string}`. Normalize an independently obtained complete GET snapshot to these three writable file properties; do not omit any files. Output includes a candidate full file set, backup, per-file before/after, SHA256 digests and `requires_approval: true`. The digest detects mismatch with an optionally supplied expected digest, NOT a live revision or proof of authenticity. The backup is in the returned plan, not durable until the caller saves it. Existing manifest is preserved; check scopes before any manual use. Only a file named ToRecords with the generated marker is replaced; marker is not authentication and human edits to that file may be overwritten by a subsequent approved update. Other files are kept, but cross-file symbol collisions are not checked. No files are deleted by the planner. Do not send candidate blindly to updateContent: it replaces the entire project. Re-fetch, compare digest, review all changes, save backup securely and coordinate concurrent edits before a later update; no atomic concurrency guarantee is implemented. No API client or update/restore endpoint is included.

`examples/gas/edit_request.json` and `edit_plan.json` demonstrate a label change and preservation of a separate file. `trace_report.json` is actual CLI output. Logs do not include record data or source. Trace IDs in example logs are fixed sample IDs. For live usage supply a unique ID, redirect stderr to a matching JSONL file; no automatic persistence is added to this command.

## Validation
`make test` (Python + Go), `node tests/gas_generated_test.cjs` (mock Apps Script runtime, no Google access). Build Go with `make build-go`. Rust compiler unavailable in this environment; no Wasm or V45 integration performed. AppSpec v1.0 is reused unchanged; schema-wide code generation and AppSheet exports deferred. Source artifacts and logs are samples, not credentials.
