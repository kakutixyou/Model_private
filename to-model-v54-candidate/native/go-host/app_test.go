package main

import "testing"

func sampleApp() AppSpec {
	return AppSpec{"1.0", "記録", []AppField{{"minutes", "時間", "number"}}}
}
func TestAppEdit(t *testing.T) {
	s := sampleApp()
	r := applyApp(AppRequest{s, &AppEdit{"field_label", "minutes", "学習時間"}})
	if r.Status != "ok" || r.Change.Before != "時間" || r.Spec.Fields[0].Label != "学習時間" || s.Fields[0].Label != "時間" {
		t.Fatal(r)
	}
}
func TestAppTitle(t *testing.T) {
	r := applyApp(AppRequest{sampleApp(), &AppEdit{"title", "", "学習記録"}})
	if r.Status != "ok" || r.Spec.Title != "学習記録" {
		t.Fatal(r)
	}
}
func TestAppReject(t *testing.T) {
	s := sampleApp()
	s.Fields = append(s.Fields, s.Fields[0])
	if applyApp(AppRequest{Spec: s}).Error != "INVALID_APP" {
		t.Fatal("duplicate")
	}
	if applyApp(AppRequest{sampleApp(), &AppEdit{"field_label", "missing", "x"}}).Error != "FIELD_NOT_FOUND" {
		t.Fatal("missing")
	}
	if applyApp(AppRequest{sampleApp(), &AppEdit{"script", "", "x"}}).Error != "INVALID_EDIT" {
		t.Fatal("script")
	}
}
func TestAppDecode(t *testing.T) {
	var q AppRequest
	if decode([]byte(`{"spec":{"schema_version":"1.0","title":"x","fields":[],"script":"x"}}`), &q) == nil {
		t.Fatal("unknown accepted")
	}
}
