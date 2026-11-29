package main

import (
	"context"
	"crypto/sha256"
	"errors"
	"fmt"
	"os"
	"path/filepath"
	"testing"
)

func TestHost(t *testing.T) {
	root := t.TempDir()
	b := []byte("fixture")
	os.WriteFile(filepath.Join(root, "add.wasm"), b, 0600)
	m := map[string]Module{"add": {"add.wasm", fmt.Sprintf("%x", sha256.Sum256(b))}}
	good := `{"schema_version":"1.0","capability":"wasm.calculate","input":{"module_id":"add","a":20,"b":22}}`
	runner := func(context.Context, []byte) ([]byte, error) { return []byte(`{"status":"ok","value":42}`), nil }
	for _, c := range []struct {
		name, raw, want string
		run             Runner
	}{{"ok", good, "", runner}, {"duplicate", `{"schema_version":"1.0","schema_version":"1.0"}`, "INVALID_REQUEST", runner}, {"bool", `{"schema_version":"1.0","capability":"wasm.calculate","input":{"module_id":"add","a":true,"b":22}}`, "INVALID_REQUEST", runner}, {"missing", `{"schema_version":"1.0","capability":"wasm.calculate","input":{"module_id":"other","a":1,"b":2}}`, "MODULE_NOT_ALLOWED", runner}, {"worker", good, "WORKER_FAILED", func(context.Context, []byte) ([]byte, error) { return nil, errors.New("fail") }}, {"bad output", good, "WORKER_FAILED", func(context.Context, []byte) ([]byte, error) { return []byte(`{"status":"ok","value":true}`), nil }}} {
		t.Run(c.name, func(t *testing.T) {
			r := handle([]byte(c.raw), m, root, c.run)
			if r.Error != c.want || r.Fallback {
				t.Fatalf("%+v", r)
			}
			if c.want == "" && (r.Value == nil || *r.Value != 42) {
				t.Fatal(r)
			}
		})
	}
	t.Run("integrity", func(t *testing.T) {
		os.WriteFile(filepath.Join(root, "add.wasm"), []byte("tampered"), 0600)
		if r := handle([]byte(good), m, root, runner); r.Error != "MODULE_INTEGRITY_FAILED" {
			t.Fatal(r)
		}
	})
}
