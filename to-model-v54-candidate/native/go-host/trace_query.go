package main

import (
	"bufio"
	"encoding/json"
	"errors"
	"flag"
	"fmt"
	"io"
	"os"
	"path/filepath"
	"regexp"
	"strings"
	"time"
)

var traceName = regexp.MustCompile(`^[a-f0-9]{32}$`)
var traceEvents = map[string]bool{"gas.start": true, "gas.spec.validated": true, "gas.backup.prepared": true, "gas.diff.prepared": true, "gas.end": true, "decision.end": true, "bridge.start": true, "bridge.end": true, "host.start": true, "host.end": true, "request.validated": true, "module.verified": true, "worker.start": true, "worker.end": true, "rust.input.validated": true, "rust.module.compiled": true, "rust.imports.checked": true, "rust.limits.configured": true, "rust.instance.created": true, "rust.execution.completed": true, "rust.execution.rejected": true}
var traceErrors = map[string]string{"INVALID_APP": "AppSpecを確認", "INVALID_SNAPSHOT": "取得した全ファイルを確認", "STALE_SNAPSHOT": "最新版を再取得", "UNMANAGED_FILE_CONFLICT": "既存ファイルを保護し手動で確認", "DOMAIN_REVIEW_REQUIRED": "慎重な領域のためホスト側の確認が必要", "ACTION_NOT_ALLOWED": "許可された操作を確認", "INVALID_INPUT": "入力の形式・長さを確認", "EXECUTION_NOT_AUTHORIZED": "実行許可を確認", "RUNTIME_UNAVAILABLE": "ホストまたはWorkerの配置・実行ファイルを確認", "INVALID_HOST_CONFIG": "manifestとWorkerの設定を確認", "INVALID_REQUEST": "JSONの形式・入力型を確認", "CAPABILITY_UNAVAILABLE": "機能登録を確認", "MODULE_NOT_ALLOWED": "モジュールの許可リストを確認", "MODULE_INTEGRITY_FAILED": "信頼済みモジュールのハッシュを確認。検証を無効化しない", "HOST_IO_ERROR": "ファイル権限・配置を確認", "TIMEOUT": "実行制限と処理時間を確認", "WORKER_FAILED": "Workerのビルド・終了状態を確認", "EXECUTION_REJECTED": "Wasmの仕様・制限・importを確認", "HOST_FAILED": "ホストの終了状態とレスポンス形式を確認", "REPEATED_ACTION": "同一要求の再実行を停止", "STEP_BUDGET_EXCEEDED": "実行回数の予算を確認", "TIME_BUDGET_EXCEEDED": "処理全体の時間予算を確認"}

type TraceRow struct {
	Timestamp string `json:"timestamp"`
	ID        string `json:"trace_id"`
	Component string `json:"component"`
	Event     string `json:"event"`
	Status    string `json:"status,omitempty"`
	Error     string `json:"error,omitempty"`
	Elapsed   *int64 `json:"elapsed_ms,omitempty"`
}
type TraceReport struct {
	Rows      []TraceRow        `json:"rows"`
	Invalid   int               `json:"invalid_rows"`
	Diagnosis map[string]string `json:"diagnosis"`
	Files     int               `json:"files_scanned"`
	Partial   bool              `json:"partial"`
}

func queryTraces(dir, filterID, component string, failed bool, limit int) (TraceReport, error) {
	report := TraceReport{Rows: []TraceRow{}, Diagnosis: map[string]string{}}
	if limit < 1 || limit > 1000 || (filterID != "" && !traceName.MatchString(filterID)) {
		return report, errors.New("invalid query")
	}
	if component != "" && component != "python-bridge" && component != "go-host" && component != "rust-worker" {
		return report, errors.New("invalid component")
	}
	d, e := os.Open(dir)
	if e != nil {
		return report, e
	}
	defer d.Close()
	// Bound directory enumeration as well as file size; never follow symbolic links.
	for {
		entries, err := d.ReadDir(128)
		for _, f := range entries {
			if f.Type()&os.ModeSymlink != 0 || !strings.HasSuffix(f.Name(), ".jsonl") {
				continue
			}
			tid := strings.TrimSuffix(f.Name(), ".jsonl")
			if !traceName.MatchString(tid) || (filterID != "" && tid != filterID) {
				continue
			}
			info, e := f.Info()
			if e != nil || !info.Mode().IsRegular() {
				report.Partial = true
				continue
			}
			if report.Files >= 256 || len(report.Rows) >= limit {
				report.Partial = true
				return report, nil
			}
			report.Files++
			if info.Size() > 262144 {
				report.Partial = true
				continue
			}
			p, e := os.Open(filepath.Join(dir, f.Name()))
			if e != nil {
				report.Partial = true
				continue
			}
			s := bufio.NewScanner(io.LimitReader(p, 262145))
			s.Buffer(make([]byte, 4096), 16384)
			for s.Scan() {
				var r TraceRow
				if json.Unmarshal(s.Bytes(), &r) != nil || r.ID != tid || !traceEvents[r.Event] || (r.Component != "go-host" && r.Component != "python-bridge" && r.Component != "rust-worker") {
					report.Invalid++
					continue
				}
				if _, e := time.Parse(time.RFC3339Nano, r.Timestamp); e != nil {
					report.Invalid++
					continue
				}
				if r.Status != "" && r.Status != "ok" && r.Status != "failed" {
					report.Invalid++
					continue
				}
				if r.Error != "" && traceErrors[r.Error] == "" {
					report.Invalid++
					continue
				}
				if r.Elapsed != nil && (*r.Elapsed < 0 || *r.Elapsed > 86400000) {
					report.Invalid++
					continue
				}
				if strings.HasPrefix(r.Event, "rust.") {
					r.Component = "rust-worker"
				}
				if component != "" && component != r.Component {
					continue
				}
				if failed && r.Status != "failed" && r.Error == "" && r.Event != "rust.execution.rejected" {
					continue
				}
				if len(report.Rows) >= limit {
					report.Partial = true
					break
				}
				report.Rows = append(report.Rows, r)
				if r.Error != "" {
					report.Diagnosis[r.Error] = traceErrors[r.Error]
				}
			}
			if s.Err() != nil {
				report.Partial = true
			}
			p.Close()
		}
		if err == io.EOF {
			break
		}
		if err != nil {
			return report, err
		}
	}
	return report, nil
}
func traceCLI(args []string) int {
	fs := flag.NewFlagSet("trace", flag.ContinueOnError)
	dir := fs.String("dir", "logs/traces", "trusted log directory")
	tid := fs.String("id", "", "trace id")
	comp := fs.String("component", "", "component")
	failed := fs.Bool("errors", false, "errors only")
	limit := fs.Int("limit", 200, "max rows (1-1000)")
	if fs.Parse(args) != nil || fs.NArg() != 0 {
		return 2
	}
	r, e := queryTraces(*dir, *tid, *comp, *failed, *limit)
	if e != nil {
		fmt.Fprintln(os.Stderr, "trace query failed")
		return 1
	}
	enc := json.NewEncoder(os.Stdout)
	enc.SetIndent("", "  ")
	if enc.Encode(r) != nil {
		return 1
	}
	return 0
}
