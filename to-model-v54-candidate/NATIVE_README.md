# V47 candidate / Runtime & Reasoning 0.6.0

Go host + Rust Wasmtime worker. The Go host can be invoked independently of Python. The existing Python worker is retained ONLY for migration and regression testing, never automatically selected by NativeWasmBridge. Existing V45 production source was not available, so this archive extends the V46 candidate only.

## Windows PowerShell (from extracted root)

```powershell
Push-Location native/rust-worker
cargo build --release
Pop-Location
Push-Location native/go-host
go test ./...
go build -o to-wasm-host.exe .
Pop-Location
$manifest = (Resolve-Path examples/native_manifest.json).Path
$worker = (Resolve-Path native/rust-worker/target/release/to-wasm-worker.exe).Path
Get-Content examples/wasm_request.json -Raw | & native/go-host/to-wasm-host.exe $manifest $worker
```
Expected (not verified with actual Rust worker): value 42. First Cargo build requires network. Generate and retain Cargo.lock, audit and update dependencies before deployment. Wasmtime 31 is a prototype dependency, not a claim of current security support.

Python model connection: `DecisionGateway(wasm=NativeWasmBridge(host, manifest, worker))` passed into existing TurnGateway; host must independently authorize execution. Paths must be trusted host configuration, not model text. Instantiate budget per turn. Direct Go CLI is one request per process; no cross-request budget in Go yet. No automatic fallback. Rust worker accepts only fixed calculate(i32,i32)->i32, denies all imports including WASI, uses fuel and store limits. Go enforces a 3-second worker deadline; this does not cap host-wide memory or all compilation overhead. Trusted module manifest and binaries only; not suitable for arbitrary untrusted modules without OS sandbox, resource controls and security review. No Rust toolchain/network in development environment; Rust compilation and real Wasm execution unverified. Go tests use mock worker; Python tests use existing legacy tests and mock native calls. No model training or real V45 integration.
