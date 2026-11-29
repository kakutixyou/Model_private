package main

import (
	"strings"
	"testing"
)

func sampleGas() AppSpec {
	return AppSpec{"1.0", "出欠管理", []AppField{{"student", "氏名", "text"}, {"date", "日付", "date"}, {"present", "出席", "boolean"}}}
}
func TestGasNew(t *testing.T) {
	r := gasPlan(GasRequest{Spec: sampleGas()})
	if r.Status != "prepared" || len(r.Candidate.Files) != 2 || !r.RequiresApproval || !strings.Contains(r.Candidate.Files[1].Source, "toAppendRecord") {
		t.Fatal(r)
	}
}
func TestGasPreserve(t *testing.T) {
	c := ScriptContent{[]ScriptFile{{"appsscript", "JSON", "{}"}, {"Code", "SERVER_JS", "function old(){}"}, {"ToRecords", "SERVER_JS", gasMarker + "old"}}}
	r := gasPlan(GasRequest{sampleGas(), &c, gasDigest(c)})
	if r.Status != "prepared" || r.Candidate.Files[1] != c.Files[1] || r.Backup.Files[2] != c.Files[2] || len(r.Changes) != 1 || r.Changes[0].Before.Source != c.Files[2].Source {
		t.Fatal(r)
	}
}
func TestGasConflict(t *testing.T) {
	c := ScriptContent{[]ScriptFile{{"appsscript", "JSON", "{}"}, {"ToRecords", "SERVER_JS", "user code"}}}
	if gasPlan(GasRequest{Spec: sampleGas(), Existing: &c}).Error != "UNMANAGED_FILE_CONFLICT" {
		t.Fatal("conflict")
	}
}
func TestGasStale(t *testing.T) {
	c := ScriptContent{[]ScriptFile{{"appsscript", "JSON", "{}"}}}
	if gasPlan(GasRequest{sampleGas(), &c, "stale"}).Error != "STALE_SNAPSHOT" {
		t.Fatal("stale")
	}
}
func TestGasInvalid(t *testing.T) {
	if gasPlan(GasRequest{}).Error != "INVALID_APP" {
		t.Fatal("invalid")
	}
	c := ScriptContent{[]ScriptFile{{"Code", "SERVER_JS", "x"}}}
	if gasPlan(GasRequest{Spec: sampleGas(), Existing: &c}).Error != "INVALID_SNAPSHOT" {
		t.Fatal("manifest")
	}
}
func TestGasNoChange(t *testing.T) {
	r := gasPlan(GasRequest{Spec: sampleGas()})
	r2 := gasPlan(GasRequest{sampleGas(), r.Candidate, r.CandidateDigest})
	if r2.Status != "prepared" || len(r2.Changes) != 0 || r2.CandidateDigest != r.CandidateDigest {
		t.Fatal(r2)
	}
}
