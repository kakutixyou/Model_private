package main

import (
	"bytes"
	"context"
	"crypto/rand"
	"crypto/sha256"
	"encoding/hex"
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"os"
	"os/exec"
	"path/filepath"
	"regexp"
	"time"
)

const maxInput = 65536

var id = regexp.MustCompile(`^[a-z][a-z0-9_.-]{0,63}$`)

type Input struct {
	ModuleID string `json:"module_id"`
	A        *int32 `json:"a"`
	B        *int32 `json:"b"`
}
type Request struct {
	Version    string `json:"schema_version"`
	Capability string `json:"capability"`
	Input      Input  `json:"input"`
}
type Module struct {
	Path string `json:"path"`
	SHA  string `json:"sha256"`
}
type Result struct {
	Status   string `json:"status"`
	Value    *int32 `json:"value,omitempty"`
	Error    string `json:"error,omitempty"`
	Runtime  string `json:"runtime,omitempty"`
	Fallback bool   `json:"fallback_allowed"`
}

func fail(code string) Result { return Result{Status: "failed", Error: code} }

// Reject duplicate keys at every nesting level before typed decoding.
func scan(d *json.Decoder, depth int) error {
	if depth > 32 {
		return errors.New("depth")
	}
	t, e := d.Token()
	if e != nil {
		return e
	}
	x, ok := t.(json.Delim)
	if !ok {
		return nil
	}
	switch x {
	case '{':
		seen := map[string]bool{}
		for d.More() {
			k, e := d.Token()
			if e != nil {
				return e
			}
			s, ok := k.(string)
			if !ok || seen[s] {
				return errors.New("duplicate")
			}
			seen[s] = true
			if e = scan(d, depth+1); e != nil {
				return e
			}
		}
	case '[':
		for d.More() {
			if e := scan(d, depth+1); e != nil {
				return e
			}
		}
	default:
		return errors.New("delimiter")
	}
	_, e = d.Token()
	return e
}
func decode(b []byte, v any) error {
	d := json.NewDecoder(bytes.NewReader(b))
	d.UseNumber()
	if e := scan(d, 0); e != nil {
		return e
	}
	if _, e := d.Token(); e != io.EOF {
		return errors.New("trailing")
	}
	d = json.NewDecoder(bytes.NewReader(b))
	d.DisallowUnknownFields()
	return d.Decode(v)
}
func read(r io.Reader, n int64) ([]byte, error) {
	b, e := io.ReadAll(io.LimitReader(r, n+1))
	if e == nil && int64(len(b)) > n {
		return nil, errors.New("size")
	}
	return b, e
}
func readFile(p string, n int64) ([]byte, error) {
	f, e := os.Open(p)
	if e != nil {
		return nil, e
	}
	defer f.Close()
	return read(f, n)
}

type Runner func(context.Context, []byte) ([]byte, error)

func handle(raw []byte, modules map[string]Module, root string, run Runner) Result {
	var q Request
	if len(raw) > maxInput || decode(raw, &q) != nil || q.Version != "1.0" || q.Input.A == nil || q.Input.B == nil {
		return fail("INVALID_REQUEST")
	}
	if q.Capability != "wasm.calculate" {
		return fail("CAPABILITY_UNAVAILABLE")
	}
	event("request.validated", nil)
	m, ok := modules[q.Input.ModuleID]
	if !ok || !id.MatchString(q.Input.ModuleID) {
		return fail("MODULE_NOT_ALLOWED")
	}
	b, e := readFile(filepath.Join(root, m.Path), 1048576)
	if e != nil {
		return fail("HOST_IO_ERROR")
	}
	h := sha256.Sum256(b)
	if hex.EncodeToString(h[:]) != m.SHA {
		return fail("MODULE_INTEGRITY_FAILED")
	}
	event("module.verified", nil)
	payload, _ := json.Marshal(struct {
		Wasm string `json:"wasm"`
		A    int32  `json:"a"`
		B    int32  `json:"b"`
	}{hex.EncodeToString(b), *q.Input.A, *q.Input.B})
	ctx, cancel := context.WithTimeout(context.Background(), 3*time.Second)
	defer cancel()
	event("worker.start", nil)
	out, e := run(ctx, payload)
	event("worker.end", nil)
	if ctx.Err() != nil {
		return fail("TIMEOUT")
	}
	if e != nil {
		return fail("WORKER_FAILED")
	}
	var r struct {
		Status string `json:"status"`
		Value  *int32 `json:"value"`
		Error  string `json:"error"`
	}
	if len(out) > 4096 || decode(out, &r) != nil {
		return fail("WORKER_FAILED")
	}
	if r.Status == "ok" && r.Value != nil && r.Error == "" {
		return Result{Status: "ok", Value: r.Value, Runtime: "wasmtime-rust"}
	}
	if r.Status == "failed" && r.Error == "EXECUTION_REJECTED" && r.Value == nil {
		return fail(r.Error)
	}
	return fail("WORKER_FAILED")
}

type capped struct{ bytes.Buffer }

func (c *capped) Write(p []byte) (int, error) {
	if c.Len()+len(p) > 4096 {
		return 0, errors.New("output limit")
	}
	return c.Buffer.Write(p)
}

var traceID string

func event(stage string, extra map[string]any) {
	if traceID == "" {
		return
	}
	r := map[string]any{"timestamp": time.Now().UTC().Format(time.RFC3339Nano), "trace_id": traceID, "component": "go-host", "event": stage}
	for k, v := range extra {
		r[k] = v
	}
	b, _ := json.Marshal(r)
	fmt.Fprintln(os.Stderr, string(b))
}
func main() {
	if len(os.Args) == 2 && os.Args[1] == "app" {
		os.Exit(appCLI())
	}
	if len(os.Args) > 1 && os.Args[1] == "trace" {
		os.Exit(traceCLI(os.Args[2:]))
	}

	traceID = os.Getenv("TO_TRACE_ID")
	if !regexp.MustCompile(`^[a-f0-9]{32}$`).MatchString(traceID) {
		var b [16]byte
		if _, e := rand.Read(b[:]); e == nil {
			traceID = hex.EncodeToString(b[:])
		} else {
			traceID = ""
		}
	}
	if len(os.Args) == 2 && os.Args[1] == "gas" {
		os.Exit(gasCLI())
	}
	started := time.Now()
	event("host.start", nil)
	r := fail("INVALID_HOST_CONFIG")
	if len(os.Args) == 3 {
		manifest, worker := os.Args[1], os.Args[2]
		b, e := readFile(manifest, maxInput)
		var modules map[string]Module
		if e == nil && decode(b, &modules) == nil && modules != nil && filepath.IsAbs(worker) {
			if _, e = os.Stat(worker); e != nil {
				r = fail("RUNTIME_UNAVAILABLE")
			} else if raw, e := read(os.Stdin, maxInput); e == nil {
				r = handle(raw, modules, filepath.Dir(manifest), func(ctx context.Context, p []byte) ([]byte, error) {
					cmd := exec.CommandContext(ctx, worker)
					cmd.Stdin = bytes.NewReader(p)
					var out capped
					cmd.Stdout = &out
					var diagnostic capped
					cmd.Stderr = &diagnostic
					err := cmd.Run()
					for _, line := range bytes.Split(diagnostic.Bytes(), []byte("\n")) {
						switch string(line) {
						case "input.validated", "module.compiled", "imports.checked", "limits.configured", "instance.created", "execution.completed", "execution.rejected":
							event("rust."+string(line), nil)
						}
					}
					return out.Bytes(), err
				})
			} else {
				r = fail("INVALID_REQUEST")
			}
		}
	}
	event("host.end", map[string]any{"status": r.Status, "error": r.Error, "elapsed_ms": time.Since(started).Milliseconds()})
	b, _ := json.Marshal(r)
	fmt.Println(string(b))
}
