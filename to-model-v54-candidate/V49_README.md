# V49 candidate / Runtime & Reasoning 0.8.0

V48 extension baseline; not a merged V45 checkout. Go trace query runs independently of Python and Rust. No new Python fallback.

```powershell
cd native/go-host
go test -v ./...
go build -o to-host.exe .
cd ../..
.\native\go-host\to-host.exe trace -dir logs/traces -errors
.\native\go-host\to-host.exe trace -dir logs/traces -id <32-hex-trace-id>
.\native\go-host\to-host.exe trace -dir logs/traces -component rust-worker -limit 100
```

JSON output has rows, invalid_rows, diagnosis (suggestions, not confirmed root causes), files_scanned and partial. Unknown fields are not returned; known event and error labels are allowlisted. Rust events forwarded through Go are displayed as rust-worker. Query scans up to 256 matching files, each at most 256 KiB, up to 1000 matching rows. Directory order, not newest-first. Use a trusted private log directory; not a public API or security boundary. No rotation, indexing, or cloud storage yet. Existing timestamps are collector timestamps for forwarded events, not necessarily original execution times. Rust build and real Wasm execution remain unverified; Go tests use simulated workers. Python 59 regression tests and Go test suite passed in this environment. No Transformer training or V45 integration performed.
