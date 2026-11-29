package main

import (
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestTraceQuery(t *testing.T) {
	d := t.TempDir()
	id := strings.Repeat("a", 32)
	row := `{"timestamp":"2026-11-25T23:55:18Z","trace_id":"` + id + `","component":"go-host","event":"host.end","status":"failed","error":"RUNTIME_UNAVAILABLE","secret":"private"}`
	os.WriteFile(filepath.Join(d, id+".jsonl"), []byte(row+"\ninvalid\n"), 0600)
	r, e := queryTraces(d, id, "", true, 10)
	if e != nil || len(r.Rows) != 1 || r.Invalid != 1 || r.Diagnosis["RUNTIME_UNAVAILABLE"] == "" {
		t.Fatalf("%+v %v", r, e)
	}
	r, e = queryTraces(d, id, "python-bridge", false, 10)
	if e != nil || len(r.Rows) != 0 {
		t.Fatal(r, e)
	}
	if _, e = queryTraces(d, "../x", "", false, 10); e == nil {
		t.Fatal("accepted invalid id")
	}
}
func TestTraceRustAndLimit(t *testing.T) {
	d := t.TempDir()
	id := strings.Repeat("b", 32)
	row := `{"timestamp":"2026-11-25T23:55:18Z","trace_id":"` + id + `","component":"go-host","event":"rust.execution.rejected"}`
	os.WriteFile(filepath.Join(d, id+".jsonl"), []byte(row+"\n"+row+"\n"), 0600)
	r, e := queryTraces(d, id, "rust-worker", true, 1)
	if e != nil || len(r.Rows) != 1 || !r.Partial || r.Rows[0].Component != "rust-worker" {
		t.Fatal(r, e)
	}
}
func TestSafetyTraceQuery(t *testing.T) {
	d := t.TempDir()
	id := strings.Repeat("c", 32)
	row := `{"timestamp":"2026-11-26T00:00:00Z","trace_id":"` + id + `","component":"python-bridge","event":"decision.end","status":"failed","error":"DOMAIN_REVIEW_REQUIRED"}`
	if e := os.WriteFile(filepath.Join(d, id+".jsonl"), []byte(row+"\n"), 0600); e != nil {
		t.Fatal(e)
	}
	r, e := queryTraces(d, id, "python-bridge", true, 10)
	if e != nil || len(r.Rows) != 1 || r.Diagnosis["DOMAIN_REVIEW_REQUIRED"] == "" {
		t.Fatal(r, e)
	}
}
