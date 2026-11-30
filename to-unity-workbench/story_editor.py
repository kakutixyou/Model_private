"""Small node-based story authoring UI for to.unity.story.v1."""
from __future__ import annotations

import json
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

SCHEMA = "to.unity.story.v1"


def new_story_project():
    return {"schema": SCHEMA, "stories": [{"id": "intro", "title": "新しいストーリー", "start_node": "start", "nodes": [{"id": "start", "speaker": "", "text": "ここに会話を書きます。", "choices": [], "actions": []}]}]}


class StoryEditor:
    def __init__(self, root: tk.Tk, path: Path | None = None):
        self.root = root
        self.data = new_story_project()
        self.node_index = 0
        root.title("To Unity Workbench — ストーリー編集")
        root.geometry("980x700")
        root.minsize(800, 560)
        self._build()
        if path and path.is_file(): self.load(path)
        else: self.show_node()

    def _build(self):
        self.root.columnconfigure(0, weight=1); self.root.rowconfigure(1, weight=1)
        header = ttk.Frame(self.root, padding=12); header.grid(row=0, column=0, sticky="ew")
        ttk.Label(header, text="ストーリー・ミニイベント", font=("TkDefaultFont", 18, "bold")).pack(side="left")
        ttk.Button(header, text="開く", command=self.open_file).pack(side="right", padx=4)
        ttk.Button(header, text="JSON保存", command=self.save_file).pack(side="right", padx=4)
        body = ttk.Frame(self.root, padding=12); body.grid(row=1, column=0, sticky="nsew")
        body.columnconfigure(1, weight=1); body.rowconfigure(0, weight=1)
        left = ttk.Frame(body); left.grid(row=0, column=0, sticky="ns", padx=(0, 12))
        ttk.Label(left, text="ストーリーノード").pack(anchor="w")
        self.nodes = tk.Listbox(left, width=25, height=22); self.nodes.pack(fill="y", expand=True, pady=6)
        self.nodes.bind("<<ListboxSelect>>", self.select_node)
        row = ttk.Frame(left); row.pack(fill="x")
        ttk.Button(row, text="＋ノード", command=self.add_node).pack(side="left")
        ttk.Button(row, text="削除", command=self.delete_node).pack(side="right")
        form = ttk.Frame(body); form.grid(row=0, column=1, sticky="nsew")
        form.columnconfigure(1, weight=1); form.rowconfigure(3, weight=1)
        ttk.Label(form, text="ストーリー名").grid(row=0, column=0, sticky="w", pady=5)
        self.title = tk.StringVar(); ttk.Entry(form, textvariable=self.title).grid(row=0, column=1, sticky="ew", pady=5)
        ttk.Label(form, text="ノードID（分岐先として使用）").grid(row=1, column=0, sticky="w", pady=5)
        self.node_id = tk.StringVar(); ttk.Entry(form, textvariable=self.node_id).grid(row=1, column=1, sticky="ew", pady=5)
        ttk.Label(form, text="話者").grid(row=2, column=0, sticky="w", pady=5)
        self.speaker = tk.StringVar(); ttk.Entry(form, textvariable=self.speaker).grid(row=2, column=1, sticky="ew", pady=5)
        ttk.Label(form, text="会話本文").grid(row=3, column=0, sticky="nw", pady=5)
        self.text = tk.Text(form, height=10, wrap="word"); self.text.grid(row=3, column=1, sticky="nsew", pady=5)
        ttk.Label(form, text="選択肢（1行に 表示文 | 次のノードID）").grid(row=4, column=0, columnspan=2, sticky="w", pady=(10, 4))
        self.choices = tk.Text(form, height=6, wrap="none"); self.choices.grid(row=5, column=0, columnspan=2, sticky="ew")
        ttk.Label(form, text='アクションJSON（例: [{"type":"set_flag","flag_id":"met_guide","value":true}]）').grid(row=6, column=0, columnspan=2, sticky="w", pady=(10, 4))
        self.actions = tk.Text(form, height=5, wrap="word"); self.actions.grid(row=7, column=0, columnspan=2, sticky="ew")
        footer = ttk.Frame(self.root, padding=(12, 0, 12, 12)); footer.grid(row=2, column=0, sticky="ew")
        self.status = tk.StringVar(value="分岐先ノードを作り、選択肢の次ノードIDを指定してください。")
        ttk.Label(footer, textvariable=self.status).pack(side="left")
        ttk.Button(footer, text="ノードを反映", command=self.commit_node).pack(side="right")

    def current_story(self): return self.data["stories"][0]

    def refresh(self, select=None):
        nodes = self.current_story()["nodes"]
        self.nodes.delete(0, "end")
        for node in nodes: self.nodes.insert("end", f'{node.get("id", "?")} · {node.get("speaker", "")}: {node.get("text", "")[:18]}')
        if nodes:
            index = min(select if select is not None else self.node_index, len(nodes)-1)
            self.node_index = index; self.nodes.selection_clear(0, "end"); self.nodes.selection_set(index); self.show_node()

    def show_node(self):
        nodes = self.current_story()["nodes"]
        if not nodes: return
        node = nodes[self.node_index]; self.title.set(self.current_story().get("title", ""))
        self.node_id.set(node.get("id", "")); self.speaker.set(node.get("speaker", ""))
        self.text.delete("1.0", "end"); self.text.insert("1.0", node.get("text", ""))
        self.choices.delete("1.0", "end")
        for choice in node.get("choices", []): self.choices.insert("end", f'{choice.get("label", "")} | {choice.get("next_node", "")}\n')
        self.actions.delete("1.0", "end"); self.actions.insert("1.0", json.dumps(node.get("actions", []), ensure_ascii=False, indent=2))

    def select_node(self, _event=None):
        selected = self.nodes.curselection()
        if selected:
            self.commit_node(show_error=False); self.node_index = selected[0]; self.show_node()

    def commit_node(self, show_error=True):
        nodes = self.current_story()["nodes"]
        if not nodes: return False
        node_id = self.node_id.get().strip()
        if not node_id:
            if show_error: messagebox.showerror("入力エラー", "ノードIDを入力してください。")
            return False
        try: actions = json.loads(self.actions.get("1.0", "end").strip() or "[]")
        except json.JSONDecodeError as exc:
            if show_error: messagebox.showerror("アクションJSON", str(exc))
            return False
        if not isinstance(actions, list) or not all(isinstance(a, dict) for a in actions):
            if show_error: messagebox.showerror("入力エラー", "アクションはオブジェクトの配列で入力してください。")
            return False
        choices = []
        for line in self.choices.get("1.0", "end").splitlines():
            if line.strip():
                parts = line.split("|", 1)
                if len(parts) != 2 or not parts[0].strip() or not parts[1].strip():
                    if show_error: messagebox.showerror("入力エラー", "選択肢は 表示文 | 次ノードID の形式です。")
                    return False
                choices.append({"label": parts[0].strip(), "next_node": parts[1].strip(), "conditions": [], "actions": []})
        self.current_story()["title"] = self.title.get().strip() or "新しいストーリー"
        nodes[self.node_index] = {"id": node_id, "speaker": self.speaker.get().strip(), "text": self.text.get("1.0", "end").strip(), "choices": choices, "actions": actions}
        if self.node_index == 0: self.current_story()["start_node"] = node_id
        self.refresh(self.node_index)
        return True

    def add_node(self):
        self.commit_node(show_error=False)
        self.current_story()["nodes"].append({"id": f'node_{len(self.current_story()["nodes"])+1}', "speaker": "", "text": "", "choices": [], "actions": []})
        self.refresh(len(self.current_story()["nodes"])-1)

    def delete_node(self):
        nodes = self.current_story()["nodes"]
        if len(nodes) <= 1:
            messagebox.showinfo("ノード", "最後のノードは削除できません。"); return
        del nodes[self.node_index]; self.refresh(max(0, self.node_index-1))

    def open_file(self):
        path = filedialog.askopenfilename(filetypes=[("Story JSON", "*.json")])
        if path: self.load(Path(path))

    def save_file(self):
        if not self.commit_node(): return
        errors = validate_story(self.data)
        if errors:
            messagebox.showerror("ストーリー検証", "\n".join(errors)); return
        path = filedialog.asksaveasfilename(defaultextension=".json", initialfile="story.json", filetypes=[("JSON", "*.json")])
        if path:
            Path(path).write_text(json.dumps(self.data, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
            self.status.set(f"保存しました: {path}")

    def load(self, path):
        try:
            value = json.loads(path.read_text(encoding="utf-8")); errors = validate_story(value)
            if errors: raise ValueError("\n".join(errors))
            self.data = value; self.node_index = 0; self.refresh(); self.status.set(f"読み込みました: {path}")
        except (OSError, json.JSONDecodeError, ValueError) as exc: messagebox.showerror("読み込みエラー", str(exc))


def validate_story(value):
    errors = []
    if not isinstance(value, dict) or value.get("schema") != SCHEMA: return [f"schema must be {SCHEMA}"]
    stories = value.get("stories")
    if not isinstance(stories, list) or not stories: return ["stories must contain at least one story"]
    for story in stories:
        if not isinstance(story, dict): errors.append("story must be an object"); continue
        nodes = story.get("nodes", []); ids = {n.get("id") for n in nodes if isinstance(n, dict)}
        if not story.get("id"): errors.append("story id is required")
        if story.get("start_node") not in ids: errors.append(f"story {story.get('id')}: start_node does not exist")
        for node in nodes:
            if not isinstance(node, dict) or not node.get("id"): errors.append("node id is required"); continue
            for choice in node.get("choices", []):
                if choice.get("next_node") not in ids: errors.append(f"node {node['id']}: unknown choice destination {choice.get('next_node')}")
    return errors


def main():
    import argparse
    parser = argparse.ArgumentParser(description="To Unity Workbench story editor")
    parser.add_argument("--project", type=Path)
    args = parser.parse_args()
    root = tk.Tk(); StoryEditor(root, args.project); root.mainloop()


if __name__ == "__main__": main()
