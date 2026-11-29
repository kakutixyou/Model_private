package main

import (
	"encoding/json"
	"fmt"
	"os"
	"unicode/utf8"
)

type AppField struct {
	ID    string `json:"id"`
	Label string `json:"label"`
	Type  string `json:"type"`
}
type AppSpec struct {
	Version string     `json:"schema_version"`
	Title   string     `json:"title"`
	Fields  []AppField `json:"fields"`
}
type AppEdit struct {
	Target  string `json:"target"`
	FieldID string `json:"field_id,omitempty"`
	Value   string `json:"value"`
}
type AppRequest struct {
	Spec AppSpec  `json:"spec"`
	Edit *AppEdit `json:"edit,omitempty"`
}
type AppChange struct {
	Target  string `json:"target"`
	FieldID string `json:"field_id,omitempty"`
	Before  string `json:"before"`
	After   string `json:"after"`
}
type AppResult struct {
	Status string     `json:"status"`
	Spec   *AppSpec   `json:"spec,omitempty"`
	Change *AppChange `json:"change,omitempty"`
	Error  string     `json:"error,omitempty"`
}

func boundedText(s string) bool {
	n := utf8.RuneCountInString(s)
	return utf8.ValidString(s) && n >= 1 && n <= 120
}
func validApp(s AppSpec) bool {
	if s.Version != "1.0" || !boundedText(s.Title) || len(s.Fields) < 1 || len(s.Fields) > 50 {
		return false
	}
	seen := map[string]bool{}
	for _, f := range s.Fields {
		if !id.MatchString(f.ID) || seen[f.ID] || !boundedText(f.Label) {
			return false
		}
		seen[f.ID] = true
		switch f.Type {
		case "text", "number", "date", "boolean":
		default:
			return false
		}
	}
	return true
}
func applyApp(q AppRequest) AppResult {
	if !validApp(q.Spec) {
		return AppResult{Status: "failed", Error: "INVALID_APP"}
	}
	s := q.Spec
	s.Fields = append([]AppField(nil), s.Fields...)
	if q.Edit == nil {
		return AppResult{Status: "ok", Spec: &s}
	}
	e := q.Edit
	if !boundedText(e.Value) {
		return AppResult{Status: "failed", Error: "INVALID_EDIT"}
	}
	c := AppChange{Target: e.Target, FieldID: e.FieldID, After: e.Value}
	switch e.Target {
	case "title":
		if e.FieldID != "" {
			return AppResult{Status: "failed", Error: "INVALID_EDIT"}
		}
		c.Before = s.Title
		s.Title = e.Value
	case "field_label":
		found := false
		for i := range s.Fields {
			if s.Fields[i].ID == e.FieldID {
				c.Before = s.Fields[i].Label
				s.Fields[i].Label = e.Value
				found = true
				break
			}
		}
		if !found {
			return AppResult{Status: "failed", Error: "FIELD_NOT_FOUND"}
		}
	default:
		return AppResult{Status: "failed", Error: "INVALID_EDIT"}
	}
	return AppResult{Status: "ok", Spec: &s, Change: &c}
}
func appCLI() int {
	b, e := read(os.Stdin, maxInput)
	var q AppRequest
	r := AppResult{Status: "failed", Error: "INVALID_REQUEST"}
	if e == nil && utf8.Valid(b) && decode(b, &q) == nil {
		r = applyApp(q)
	}
	if json.NewEncoder(os.Stdout).Encode(r) != nil {
		fmt.Fprintln(os.Stderr, "app response failed")
		return 1
	}
	return 0
}
