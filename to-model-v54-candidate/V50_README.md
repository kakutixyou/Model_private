# To-model V50 candidate — runtime 0.9.0

Based on V49 candidate, not the full V45 repository. Existing V45 draft editor is not included or replaced. No Transformer training was performed.

## Test / build
- `make test` runs Python and Go (not Rust).
- `make test-rust` and `make build-rust` use the new native/Cargo.toml workspace; Cargo is required. Workspace output is native/target (not native/rust-worker/target). Only the existing rust-worker is a member; add future crates once they exist. Cargo was unavailable during this release.
- Windows without Make: PowerShell `$env:PYTHONPATH = "src"`; `python -m unittest discover -s tests -v`; `cd native/go-host`; `go test -v ./...`; `go build -o to-host.exe .`.
- Go application CLI: pass UTF-8 JSON to `to-host app` on stdin. See examples/app_edit_request.json and examples/app_edit_result.json. Supports validation, title and field-label edits only. Does not render, persist, undo, or execute an application. Keep trusted base and authorization in the caller; do not use model-supplied base as authoritative. Go and Python validators coexist for migration and are not generated from schema yet.

## Policy and retrieval
`SafetyPolicy.from_file('configs/safety.json')` loads trusted configuration; pass policy to TurnGateway. Default policy is available without file loading. Host supplies domain independently of model proposal; medical domain requests other than abstain return DOMAIN_REVIEW_REQUIRED. This is a conservative review gate, not a medical risk classifier, general input/output safety system, or proof of safety. Unknown domain is not classified automatically. Existing DecisionGateway validates proposal shape; it does not validate free-form factual claims. Direct callers bypassing TurnGateway do not get this policy. Never expose those callers as an untrusted execution API.

`TurnGateway(trace=Trace('logs/traces'))` records decision.end with recognized error codes; Go trace CLI can query them. This trace is opt-in and not automatically joined to the native bridge's independent trace. No raw prompt is logged in the new event. App CLI does not emit trace events yet.

LocalIndex is a bounded in-memory substring-search prototype with source metadata and domain allowlist, not a disk loader or a replacement for KnowledgeRouter. Existing context builder is absent from this candidate; integration deferred.

## Memo decisions
- Cargo workspace, Makefile, storage ignore rules, app JSON Schema, safety/retrieval modules are included.
- prompts/ is only a reserved location; no prompt loader yet.
- Schema captures field structure but unique field IDs are enforced in code; generators not implemented. No claim of cross-language parity yet.
- Frontend package/tsconfig and legacy migration deferred until actual V45 source/import graph is available. Do not move live versioned files merely because of their names.
- Existing Python Wasm and Go/Rust sources are retained; no automatic fallback was added.
- Rust compile, real Wasm, cloud deployment, V45 integration remain unverified.
