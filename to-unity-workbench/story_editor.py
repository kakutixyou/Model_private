"""Story and mini-event authoring UI for to.unity.story.v1."""
from __future__ import annotations

import json
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

SCHEMA = "to.unity.story.v1"
ACTION_TYPES = ("set_flag", "add_party_character", "remove_party_character", "enter_ending", "call_event")
ACTION_TARGETS = {
    "set_flag": ("フラグID", "flag_id"),
    "add_party_character": ("キャラクターID", "character_id"),
    "remove_party_character": ("キャラクターID", "character_id"),
    "enter_ending": ("エンディングID", "ending_id"),
    "call_event": ("イベントID", "event_id"),
}


def new_story_project():
    return {"schema": SCHEMA, "stories": [{"id": "intro", "title": "新しいストーリー", "start_node": "start", "nodes": [{"id": "start", "speaker": "", "text": "ここに会話を書きます。", "choices": [], "actions": []}]}]}


class StoryEditor:
    def __init__(self, root: tk.Tk, path: Path | None = None):
        self.root, self.data, self.node_index = root, new_story_project(), 0
        root.title("To Unity Workbench — ストーリー編集"); root.geometry("1000x760"); root.minsize(820, 620)
        self._build()
        if path and path.is_file(): self.load(path)
        else: self.refresh()

    def _build(self):
        self.root.columnconfigure(0, weight=1); self.root.rowconfigure(1, weight=1)
        head = ttk.Frame(self.root, padding=12); head.grid(row=0, column=0, sticky="ew")
        ttk.Label(head, text="ストーリー・ミニイベント", font=("TkDefaultFont", 18, "bold")).pack(side="left")
        ttk.Button(head, text="JSONを開く", command=self.open_file).pack(side="right", padx=4)
        ttk.Button(head, text="JSON保存", command=self.save_file).pack(side="right", padx=4)
        body = ttk.Frame(self.root, padding=12); body.grid(row=1, column=0, sticky="nsew"); body.columnconfigure(1, weight=1); body.rowconfigure(0, weight=1)
        left = ttk.Frame(body); left.grid(row=0, column=0, sticky="ns", padx=(0, 12))
        ttk.Label(left, text="会話ノード").pack(anchor="w")
        self.nodes = tk.Listbox(left, width=28, height=20); self.nodes.pack(fill="y", expand=True, pady=6); self.nodes.bind("<<ListboxSelect>>", self.select_node)
        row = ttk.Frame(left); row.pack(fill="x"); ttk.Button(row, text="＋ノード", command=self.add_node).pack(side="left"); ttk.Button(row, text="削除", command=self.delete_node).pack(side="right")
        form = ttk.Frame(body); form.grid(row=0, column=1, sticky="nsew"); form.columnconfigure(1, weight=1); form.rowconfigure(3, weight=1)
        self.title = tk.StringVar(); self.node_id = tk.StringVar(); self.speaker = tk.StringVar()
        for r, label, var in [(0,"ストーリー名",self.title),(1,"ノードID",self.node_id),(2,"話者",self.speaker)]:
            ttk.Label(form, text=label).grid(row=r,column=0,sticky="w",pady=4); ttk.Entry(form,textvariable=var).grid(row=r,column=1,sticky="ew",pady=4)
        ttk.Label(form,text="会話本文").grid(row=3,column=0,sticky="nw",pady=4); self.text=tk.Text(form,height=5,wrap="word"); self.text.grid(row=3,column=1,sticky="nsew",pady=4)
        choices = ttk.LabelFrame(form,text="選択肢（分岐）",padding=8); choices.grid(row=4,column=0,columnspan=2,sticky="ew",pady=(10,5)); choices.columnconfigure(0,weight=1)
        self.choice_tree=ttk.Treeview(choices,columns=("label","next"),show="headings",height=4); self.choice_tree.heading("label",text="表示文"); self.choice_tree.heading("next",text="次ノードID"); self.choice_tree.column("label",width=260); self.choice_tree.column("next",width=160); self.choice_tree.grid(row=0,column=0,columnspan=3,sticky="ew")
        self.choice_label=tk.StringVar(); self.choice_next=tk.StringVar()
        ttk.Entry(choices,textvariable=self.choice_label).grid(row=1,column=0,sticky="ew",padx=(0,4),pady=5); ttk.Entry(choices,textvariable=self.choice_next).grid(row=1,column=1,sticky="ew",padx=4,pady=5)
        ttk.Button(choices,text="選択肢を追加",command=self.add_choice).grid(row=1,column=2,padx=4); ttk.Button(choices,text="選択肢を削除",command=self.delete_choice).grid(row=2,column=2,padx=4)
        actions=ttk.LabelFrame(form,text="ノード開始時のアクション",padding=8); actions.grid(row=5,column=0,columnspan=2,sticky="ew",pady=5); actions.columnconfigure(0,weight=1)
        self.action_tree=ttk.Treeview(actions,columns=("type","target"),show="headings",height=3); self.action_tree.heading("type",text="処理"); self.action_tree.heading("target",text="対象ID"); self.action_tree.column("type",width=210); self.action_tree.column("target",width=250); self.action_tree.grid(row=0,column=0,columnspan=4,sticky="ew")
        self.action_type=tk.StringVar(value=ACTION_TYPES[0]); self.action_target=tk.StringVar(); self.action_value=tk.BooleanVar(value=True)
        ttk.Combobox(actions,textvariable=self.action_type,values=ACTION_TYPES,state="readonly",width=25).grid(row=1,column=0,sticky="w",pady=5)
        self.target_label=ttk.Label(actions,text="フラグID"); self.target_label.grid(row=1,column=1,sticky="e")
        self.target_entry=ttk.Entry(actions,textvariable=self.action_target,width=24); self.target_entry.grid(row=1,column=2,sticky="ew",padx=5)
        self.value_check=ttk.Checkbutton(actions,text="true",variable=self.action_value); self.value_check.grid(row=1,column=3,sticky="w")
        ttk.Button(actions,text="アクション追加",command=self.add_action).grid(row=2,column=2,sticky="e"); ttk.Button(actions,text="削除",command=self.delete_action).grid(row=2,column=3,sticky="w")
        self.action_type.trace_add("write",lambda *_:self._action_type_changed())
        footer=ttk.Frame(self.root,padding=12); footer.grid(row=2,column=0,sticky="ew"); self.status=tk.StringVar(value="分岐先ノードを作り、選択肢から指定してください。"); ttk.Label(footer,textvariable=self.status).pack(side="left"); ttk.Button(footer,text="ノードを反映",command=self.commit_node).pack(side="right")

    def current_story(self): return self.data["stories"][0]
    def current_node(self): return self.current_story()["nodes"][self.node_index]

    def refresh(self, select=None):
        nodes=self.current_story()["nodes"]; self.nodes.delete(0,"end")
        for node in nodes:self.nodes.insert("end",f'{node.get("id","?")} · {node.get("speaker","")}: {node.get("text","")[:22]}')
        if nodes:self.node_index=min(self.node_index if select is None else select,len(nodes)-1); self.nodes.selection_clear(0,"end"); self.nodes.selection_set(self.node_index); self.show_node()

    def show_node(self):
        if not self.current_story()["nodes"]:return
        n=self.current_node(); self.title.set(self.current_story().get("title","")); self.node_id.set(n.get("id","")); self.speaker.set(n.get("speaker","")); self.text.delete("1.0","end"); self.text.insert("1.0",n.get("text",""))
        self.choice_tree.delete(*self.choice_tree.get_children())
        for c in n.get("choices",[]):self.choice_tree.insert("","end",values=(c.get("label",""),c.get("next_node","")))
        self.action_tree.delete(*self.action_tree.get_children())
        for a in n.get("actions",[]):self.action_tree.insert("","end",values=(a.get("type",""),self._target_value(a)))

    @staticmethod
    def _target_value(action):
        for key in ("flag_id","character_id","ending_id","event_id"):
            if key in action:return str(action[key])
        return "true" if action.get("value") is True else ("false" if action.get("value") is False else "")

    def select_node(self,_event=None):
        selection=self.nodes.curselection()
        if selection:self.node_index=selection[0]; self.show_node()

    def _action_type_changed(self):
        kind=self.action_type.get(); label,key=ACTION_TARGETS.get(kind,("対象ID","")); self.target_label.configure(text=label); self.value_check.grid() if kind=="set_flag" else self.value_check.grid_remove()

    def add_choice(self):
        label,next_node=self.choice_label.get().strip(),self.choice_next.get().strip()
        if not label or not next_node:messagebox.showerror("入力エラー","表示文と次ノードIDを入力してください。",parent=self.root);return
        self.current_node().setdefault("choices",[]).append({"label":label,"next_node":next_node,"conditions":[],"actions":[]}); self.choice_label.set(""); self.choice_next.set(""); self.show_node()

    def delete_choice(self):
        selection=self.choice_tree.selection()
        if selection:
            index=self.choice_tree.index(selection[0]); del self.current_node()["choices"][index]; self.show_node()

    def add_action(self):
        kind=self.action_type.get(); label,key=ACTION_TARGETS[kind]; target=self.action_target.get().strip()
        if not target:messagebox.showerror("入力エラー",label+"を入力してください。",parent=self.root);return
        action={"type":kind}
        if key:action[key]=target
        if kind=="set_flag":action["value"]=bool(self.action_value.get())
        self.current_node().setdefault("actions",[]).append(action); self.action_target.set(""); self.show_node()

    def delete_action(self):
        selection=self.action_tree.selection()
        if selection:
            index=self.action_tree.index(selection[0]); del self.current_node()["actions"][index]; self.show_node()

    def commit_node(self,show_error=True):
        node_id=self.node_id.get().strip()
        if not node_id:
            if show_error:messagebox.showerror("入力エラー","ノードIDを入力してください。",parent=self.root)
            return False
        story=self.current_story(); node=self.current_node(); node.update(id=node_id,speaker=self.speaker.get().strip(),text=self.text.get("1.0","end").strip())
        story["title"]=self.title.get().strip() or "新しいストーリー"
        if self.node_index==0:story["start_node"]=node_id
        self.refresh(self.node_index); return True

    def add_node(self):
        self.commit_node(False); self.current_story()["nodes"].append({"id":f'node_{len(self.current_story()["nodes"])+1}',"speaker":"","text":"","choices":[],"actions":[]}); self.refresh(len(self.current_story()["nodes"])-1)

    def delete_node(self):
        nodes=self.current_story()["nodes"]
        if len(nodes)<=1:messagebox.showinfo("ノード","最後のノードは削除できません。",parent=self.root);return
        del nodes[self.node_index]; self.refresh(max(0,self.node_index-1))

    def open_file(self):
        path=filedialog.askopenfilename(filetypes=[("Story JSON","*.json")],parent=self.root)
        if path:self.load(Path(path))

    def save_file(self):
        if not self.commit_node():return
        errors=validate_story(self.data)
        if errors:messagebox.showerror("ストーリー検証","\n".join(errors),parent=self.root);return
        path=filedialog.asksaveasfilename(defaultextension=".json",initialfile="story.json",filetypes=[("JSON","*.json")],parent=self.root)
        if path:
            Path(path).write_text(json.dumps(self.data,ensure_ascii=False,indent=2)+"\n",encoding="utf-8"); self.status.set(f"保存しました: {path}")

    def load(self,path):
        try:
            value=json.loads(path.read_text(encoding="utf-8")); errors=validate_story(value)
            if errors:raise ValueError("\n".join(errors))
            self.data=value; self.node_index=0; self.refresh(); self.status.set(f"読み込みました: {path}")
        except (OSError,json.JSONDecodeError,ValueError) as exc:messagebox.showerror("読み込みエラー",str(exc),parent=self.root)


def validate_story(value):
    errors=[]
    if not isinstance(value,dict) or value.get("schema")!=SCHEMA:return [f"schema must be {SCHEMA}"]
    stories=value.get("stories")
    if not isinstance(stories,list) or not stories:return ["stories must contain at least one story"]
    story_ids=set()
    for story in stories:
        if not isinstance(story,dict):errors.append("story must be an object");continue
        sid=story.get("id")
        if not sid:errors.append("story id is required")
        elif sid in story_ids:errors.append(f"duplicate story id: {sid}")
        story_ids.add(sid)
        nodes=story.get("nodes",[])
        if not isinstance(nodes,list):errors.append(f"story {sid}: nodes must be a list");continue
        ids=[n.get("id") for n in nodes if isinstance(n,dict)]; node_ids=set(ids)
        if len(ids)!=len(node_ids):errors.append(f"story {sid}: duplicate node id")
        if story.get("start_node") not in node_ids:errors.append(f"story {sid}: start_node does not exist")
        for node in nodes:
            if not isinstance(node,dict) or not node.get("id"):errors.append("node id is required");continue
            for choice in node.get("choices",[]):
                if not isinstance(choice,dict) or choice.get("next_node") not in node_ids:errors.append(f"node {node['id']}: unknown choice destination")
            for action in node.get("actions",[]):
                if not isinstance(action,dict) or action.get("type") not in ACTION_TYPES:errors.append(f"node {node['id']}: unsupported action")
                elif action["type"]=="call_event" and not action.get("event_id"):errors.append(f"node {node['id']}: call_event requires event_id")
    return errors


def main():
    import argparse
    parser=argparse.ArgumentParser(description="To Unity Workbench story editor");parser.add_argument("--project",type=Path);args=parser.parse_args();root=tk.Tk();StoryEditor(root,args.project);root.mainloop()


if __name__=="__main__":main()
