"""Visual character, stage and safe-event editor for To Unity Workbench."""
from __future__ import annotations

import json
import random
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

BG = "#11151e"
PANEL = "#1a202d"
FIELD = "#101620"
TEXT = "#eef2fc"
MUTED = "#aab7cc"
ACCENT = "#9de6cd"
BORDER = "#313d52"
TERRAIN = {"草地": "#355d4b", "道": "#8b795f", "水": "#315d7a", "壁": "#454d5b"}
TRIGGERS = ["interact", "enter_area", "use_item", "use_skill", "defeat_enemy", "quest_condition", "walk_steps"]
ACTIONS = ["add_party_character", "enter_ending", "force_battle", "random_battle"]
STAT_KEYS = ["hp", "mp", "attack", "defense", "speed"]


def new_project():
    return {
        "schema": "to.unity.content.v1",
        "project": {"title": "新しいゲーム", "mode": "3d", "starting_scene": "entry"},
        "characters": [], "events": [],
        "stage": {"width": 12, "height": 8, "background_asset": "", "tiles": []},
    }


class ContentEditor:
    def __init__(self, root: tk.Tk, initial: Path | None = None):
        self.root = root
        self.data = new_project()
        self.current_character = None
        self.current_event = None
        self.root.title("To Unity Workbench — コンテンツ編集")
        self.root.geometry("1120x780")
        self.root.minsize(900, 650)
        self.root.configure(bg=BG)
        self._style()
        self._build()
        self._new_stage()
        if initial and initial.exists():
            self.load(initial)
        else:
            self._refresh_all()

    def _style(self):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(".", background=PANEL, foreground=TEXT, fieldbackground=FIELD,
                        bordercolor=BORDER, troughcolor=FIELD, font=("TkDefaultFont", 10))
        style.configure("TFrame", background=PANEL)
        style.configure("TLabel", background=PANEL, foreground=TEXT)
        style.configure("Muted.TLabel", foreground=MUTED)
        style.configure("Header.TLabel", background=BG, font=("TkDefaultFont", 22, "bold"))
        style.configure("TButton", padding=(10, 7), background="#293549")
        style.map("TButton", background=[("active", "#3c4b62")])
        style.configure("Primary.TButton", background=ACCENT, foreground=BG)
        style.configure("TEntry", padding=7, fieldbackground=FIELD)
        style.configure("TCombobox", padding=6, fieldbackground=FIELD)
        style.configure("TNotebook.Tab", padding=(14, 8))

    def _build(self):
        shell = ttk.Frame(self.root, padding=20)
        shell.pack(fill="both", expand=True)
        shell.rowconfigure(1, weight=1); shell.columnconfigure(0, weight=1)
        top = ttk.Frame(shell); top.grid(row=0, column=0, sticky="ew", pady=(0, 14))
        ttk.Label(top, text="コンテンツ編集", style="Header.TLabel").pack(side="left")
        ttk.Button(top, text="JSONを開く", command=self.open_file).pack(side="right", padx=(6, 0))
        ttk.Button(top, text="JSONを保存", style="Primary.TButton", command=self.save_file).pack(side="right")
        self.tabs = ttk.Notebook(shell); self.tabs.grid(row=1, column=0, sticky="nsew")
        self._build_characters(); self._build_stage(); self._build_events(); self._build_json()
        self.status = tk.StringVar(value="キャラクター・ステージ・イベントを編集できます。")
        ttk.Label(shell, textvariable=self.status, style="Muted.TLabel").grid(row=2, column=0, sticky="w", pady=(10, 0))

    def _build_characters(self):
        tab = ttk.Frame(self.tabs, padding=14); self.tabs.add(tab, text="キャラクター")
        tab.columnconfigure(1, weight=1); tab.rowconfigure(0, weight=1)
        left = ttk.Frame(tab); left.grid(row=0, column=0, sticky="nsw", padx=(0, 16))
        self.character_list = tk.Listbox(left, width=24, height=20, bg=FIELD, fg=TEXT,
                                          selectbackground="#325575", borderwidth=0)
        self.character_list.pack(fill="y", expand=True)
        self.character_list.bind("<<ListboxSelect>>", self._select_character)
        row = ttk.Frame(left); row.pack(fill="x", pady=(8, 0))
        ttk.Button(row, text="＋追加", command=self.add_character).pack(side="left")
        ttk.Button(row, text="削除", command=self.delete_character).pack(side="right")
        form = ttk.Frame(tab, padding=14); form.grid(row=0, column=1, sticky="nsew")
        form.columnconfigure(1, weight=1)
        self.char_vars = {key: tk.StringVar() for key in ("id", "name", "model_asset", "animation_asset", "idle_animation", "walk_animation", "attack_animation")}
        r = 0
        for key, label in [("id", "ID"), ("name", "表示名"), ("model_asset", "モデル / 画像アセット"),
                           ("animation_asset", "Animator / アニメーションアセット"), ("idle_animation", "待機クリップ名"),
                           ("walk_animation", "歩行クリップ名"), ("attack_animation", "攻撃クリップ名")]:
            ttk.Label(form, text=label).grid(row=r, column=0, sticky="w", pady=5)
            ttk.Entry(form, textvariable=self.char_vars[key]).grid(row=r, column=1, sticky="ew", padx=8, pady=5)
            if key.endswith("asset"):
                ttk.Button(form, text="参照", command=lambda k=key: self._pick_asset(self.char_vars[k])).grid(row=r, column=2)
            r += 1
        ttk.Label(form, text="ステータス", font=("TkDefaultFont", 12, "bold")).grid(row=r, column=0, columnspan=3, sticky="w", pady=(15, 5)); r += 1
        self.stat_vars = {key: tk.StringVar(value="10") for key in STAT_KEYS}
        for key in STAT_KEYS:
            ttk.Label(form, text=key.upper()).grid(row=r, column=0, sticky="w", pady=4)
            ttk.Entry(form, textvariable=self.stat_vars[key], width=12).grid(row=r, column=1, sticky="w", padx=8, pady=4)
            r += 1
        self.char_preview = tk.Canvas(form, width=230, height=120, bg=FIELD, highlightthickness=0)
        self.char_preview.grid(row=0, column=3, rowspan=8, padx=(16, 0), sticky="n")
        self.char_vars["model_asset"].trace_add("write", lambda *_: self._draw_character_preview())
        ttk.Label(form, text="プレビュー（モデルの配置先を確認）", style="Muted.TLabel").grid(row=8, column=3, sticky="n", padx=(16, 0))
        ttk.Button(form, text="変更を反映", command=self.commit_character).grid(row=r+1, column=0, sticky="w", pady=15)

    def _build_stage(self):
        tab = ttk.Frame(self.tabs, padding=14); self.tabs.add(tab, text="地形・見た目")
        tab.columnconfigure(0, weight=1); tab.rowconfigure(1, weight=1)
        toolbar = ttk.Frame(tab); toolbar.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        ttk.Label(toolbar, text="ペイント").pack(side="left")
        self.terrain_var = tk.StringVar(value="草地")
        ttk.Combobox(toolbar, textvariable=self.terrain_var, values=list(TERRAIN), state="readonly", width=9).pack(side="left", padx=7)
        ttk.Button(toolbar, text="この地形のアセットを選択", command=self.pick_tile_asset).pack(side="left", padx=4)
        self.tile_asset_label = tk.StringVar(value="アセット未指定（色で表示）")
        ttk.Label(toolbar, textvariable=self.tile_asset_label, style="Muted.TLabel").pack(side="left", padx=7)
        ttk.Button(toolbar, text="背景アセット", command=self.pick_background).pack(side="right")
        self.stage_canvas = tk.Canvas(tab, bg=FIELD, highlightthickness=0)
        self.stage_canvas.grid(row=1, column=0, sticky="nsew")
        self.stage_canvas.bind("<Button-1>", self.paint_tile)
        self.stage_canvas.bind("<Configure>", lambda _e: self.draw_stage())
        self.stage_hint = tk.StringVar(value="マスをクリックして地形を配置。地形アセットは参照パスとしてJSONに保存します。")
        ttk.Label(tab, textvariable=self.stage_hint, style="Muted.TLabel").grid(row=2, column=0, sticky="w", pady=(8, 0))

    def _build_events(self):
        tab = ttk.Frame(self.tabs, padding=14); self.tabs.add(tab, text="イベント")
        tab.columnconfigure(1, weight=1); tab.rowconfigure(0, weight=1)
        left = ttk.Frame(tab); left.grid(row=0, column=0, sticky="nsw", padx=(0, 14))
        self.event_list = tk.Listbox(left, width=25, height=20, bg=FIELD, fg=TEXT, selectbackground="#325575", borderwidth=0)
        self.event_list.pack(fill="y", expand=True); self.event_list.bind("<<ListboxSelect>>", self._select_event)
        actions = ttk.Frame(left); actions.pack(fill="x", pady=(8, 0))
        ttk.Button(actions, text="＋追加", command=self.add_event).pack(side="left")
        ttk.Button(actions, text="削除", command=self.delete_event).pack(side="right")
        form = ttk.Frame(tab, padding=12); form.grid(row=0, column=1, sticky="nsew"); form.columnconfigure(1, weight=1)
        self.event_vars = {k: tk.StringVar() for k in ("id", "trigger", "action", "target_id", "base_chance", "step_interval", "step_increase", "candidates", "heal_after_battle")}
        rows = [("id", "イベントID"), ("trigger", "発生条件"), ("action", "実行内容"), ("target_id", "対象ID（キャラ / エンディング等）")]
        for r, (key, label) in enumerate(rows):
            ttk.Label(form, text=label).grid(row=r, column=0, sticky="w", pady=5)
            if key in ("trigger", "action"):
                values = TRIGGERS if key == "trigger" else ACTIONS
                ttk.Combobox(form, textvariable=self.event_vars[key], values=values, state="readonly").grid(row=r, column=1, sticky="ew", padx=8, pady=5)
            else:
                ttk.Entry(form, textvariable=self.event_vars[key]).grid(row=r, column=1, sticky="ew", padx=8, pady=5)
        ttk.Label(form, text="歩数イベント用：基礎確率 / 判定間隔ごとの上昇率（%）").grid(row=4, column=0, columnspan=2, sticky="w", pady=(12, 4))
        prob = ttk.Frame(form); prob.grid(row=5, column=0, columnspan=2, sticky="w")
        ttk.Label(prob, text="基礎% ").pack(side="left"); ttk.Entry(prob, textvariable=self.event_vars["base_chance"], width=8).pack(side="left", padx=(0, 12))
        ttk.Label(prob, text="何歩ごと ").pack(side="left"); ttk.Entry(prob, textvariable=self.event_vars["step_interval"], width=8).pack(side="left", padx=(0, 12))
        ttk.Label(prob, text="上昇% ").pack(side="left"); ttk.Entry(prob, textvariable=self.event_vars["step_increase"], width=8).pack(side="left")
        ttk.Label(form, text="ランダムバトル候補（1行に enemy_id,weight）").grid(row=6, column=0, columnspan=2, sticky="w", pady=(12, 4))
        self.candidates_text = tk.Text(form, height=4, bg=FIELD, fg=TEXT, insertbackground=TEXT, borderwidth=0)
        self.candidates_text.grid(row=7, column=0, columnspan=2, sticky="ew")
        ttk.Checkbutton(form, text="戦闘終了後にパーティを全回復", variable=self.event_vars["heal_after_battle"]).grid(row=8, column=0, columnspan=2, sticky="w", pady=10)
        bottom = ttk.Frame(form); bottom.grid(row=9, column=0, columnspan=2, sticky="ew", pady=8)
        ttk.Button(bottom, text="イベントを反映", command=self.commit_event).pack(side="left")
        ttk.Label(bottom, text="確率を試す歩数").pack(side="left", padx=(20, 5))
        self.sim_steps = tk.StringVar(value="100"); ttk.Entry(bottom, textvariable=self.sim_steps, width=8).pack(side="left")
        ttk.Button(bottom, text="確率を計算", command=self.simulate_probability).pack(side="left", padx=6)
        self.prob_result = tk.StringVar(value="")
        ttk.Label(form, textvariable=self.prob_result, style="Muted.TLabel", wraplength=600).grid(row=10, column=0, columnspan=2, sticky="w")
        ttk.Label(form, text="イベントはJSONの安全な命令として保存され、任意コードは実行しません。", style="Muted.TLabel", wraplength=600).grid(row=11, column=0, columnspan=2, sticky="w", pady=(12, 0))

    def _build_json(self):
        tab = ttk.Frame(self.tabs, padding=12); self.tabs.add(tab, text="JSONプレビュー")
        tab.rowconfigure(0, weight=1); tab.columnconfigure(0, weight=1)
        self.json_view = tk.Text(tab, bg=FIELD, fg=TEXT, insertbackground=TEXT, font="TkFixedFont", wrap="none", borderwidth=0)
        self.json_view.grid(row=0, column=0, sticky="nsew")
        ttk.Button(tab, text="プレビューを更新", command=self.update_json).grid(row=1, column=0, sticky="w", pady=(8, 0))

    def _new_stage(self):
        stage = self.data["stage"]
        stage.setdefault("width", 12); stage.setdefault("height", 8); stage.setdefault("tiles", [])
        w, h = stage["width"], stage["height"]
        old = {(t["x"], t["y"]): t for t in stage["tiles"]}
        stage["tiles"] = [old.get((x, y), {"x": x, "y": y, "terrain": "草地", "asset": ""}) for y in range(h) for x in range(w)]

    def _refresh_all(self):
        self._refresh_characters(); self._refresh_events(); self.draw_stage(); self.update_json()

    def _refresh_characters(self):
        self.character_list.delete(0, "end")
        for c in self.data["characters"]: self.character_list.insert("end", f'{c.get("name", "?")}  [{c.get("id", "")} ]')

    def _refresh_events(self):
        self.event_list.delete(0, "end")
        for e in self.data["events"]: self.event_list.insert("end", f'{e.get("id", "?")}  ·  {e.get("trigger", "")}')

    def add_character(self):
        char = {"id": f"character_{len(self.data['characters'])+1}", "name": "新しいキャラクター", "stats": {k: 10 for k in STAT_KEYS}, "skills": [], "equipment": {}, "appearance": {"model_asset": "", "animation_asset": "", "animations": {"idle": "", "walk": "", "attack": ""}}}
        self.data["characters"].append(char); self._refresh_characters(); self.character_list.selection_clear(0, "end"); self.character_list.selection_set("end"); self._select_character()

    def _select_character(self, _event=None):
        sel = self.character_list.curselection()
        if not sel: return
        self.current_character = self.data["characters"][sel[0]]
        c = self.current_character; appearance = c.get("appearance", {})
        self.char_vars["id"].set(c.get("id", "")); self.char_vars["name"].set(c.get("name", ""))
        self.char_vars["model_asset"].set(appearance.get("model_asset", "")); self.char_vars["animation_asset"].set(appearance.get("animation_asset", ""))
        animations = appearance.get("animations", {})
        for key, clip in [("idle_animation", "idle"), ("walk_animation", "walk"), ("attack_animation", "attack")]: self.char_vars[key].set(animations.get(clip, ""))
        for key in STAT_KEYS: self.stat_vars[key].set(str(c.get("stats", {}).get(key, 0)))
        self._draw_character_preview()

    def commit_character(self):
        c = self.current_character
        if c is None: return
        try: stats = {key: int(var.get()) for key, var in self.stat_vars.items()}
        except ValueError:
            messagebox.showerror("入力エラー", "ステータスは整数で入力してください。", parent=self.root); return
        cid = self.char_vars["id"].get().strip()
        if not cid: messagebox.showerror("入力エラー", "キャラクターIDは必須です。", parent=self.root); return
        c.update(id=cid, name=self.char_vars["name"].get().strip(), stats=stats)
        c["appearance"] = {"model_asset": self.char_vars["model_asset"].get().strip(), "animation_asset": self.char_vars["animation_asset"].get().strip(), "animations": {"idle": self.char_vars["idle_animation"].get().strip(), "walk": self.char_vars["walk_animation"].get().strip(), "attack": self.char_vars["attack_animation"].get().strip()}}
        self._refresh_characters(); self.update_json(); self.status.set(f"キャラクター {cid} を反映しました。")

    def delete_character(self):
        sel = self.character_list.curselection()
        if sel: self.data["characters"].pop(sel[0]); self.current_character = None; self._refresh_characters(); self.update_json()

    def _draw_character_preview(self):
        if not hasattr(self, "char_preview"): return
        self.char_preview.delete("all"); self.char_preview.create_oval(90, 18, 140, 68, fill="#9de6cd", outline="")
        self.char_preview.create_rectangle(82, 65, 148, 112, fill="#577f75", outline="")
        asset = self.char_vars["model_asset"].get()
        name = Path(asset).name if asset else "モデル未指定"
        self.char_preview.create_text(115, 115, text=name[:28], fill=TEXT, font=("TkDefaultFont", 8))

    def add_event(self):
        event = {"id": f"event_{len(self.data['events'])+1}", "trigger": "interact", "conditions": [], "actions": [{"type": "add_party_character", "character_id": ""}]}
        self.data["events"].append(event); self._refresh_events(); self.event_list.selection_set("end"); self._select_event()

    def _select_event(self, _event=None):
        sel = self.event_list.curselection()
        if not sel: return
        self.current_event = self.data["events"][sel[0]]; e = self.current_event
        action = (e.get("actions") or [{}])[0]; kind = action.get("type", "add_party_character")
        target = action.get("character_id", action.get("ending_id", ""))
        battle = action.get("battle", {})
        for key, val in {"id": e.get("id", ""), "trigger": e.get("trigger", "interact"), "action": kind,
                         "target_id": target, "base_chance": battle.get("base_chance_percent", 5),
                         "step_interval": battle.get("step_interval", 10), "step_increase": battle.get("step_increase_percent", 5),
                         "heal_after_battle": bool(battle.get("heal_after_battle", False))}.items(): self.event_vars[key].set(str(val))
        self.candidates_text.delete("1.0", "end")
        for enemy in battle.get("enemies", []): self.candidates_text.insert("end", f"{enemy.get('enemy_id','')},{enemy.get('weight',1)}\n")
        self.prob_result.set("")

    def commit_event(self):
        e = self.current_event
        if e is None: return
        try:
            base = float(self.event_vars["base_chance"].get() or 0); interval = int(self.event_vars["step_interval"].get() or 1); increase = float(self.event_vars["step_increase"].get() or 0)
            if interval < 1 or not 0 <= base <= 100 or increase < 0: raise ValueError
            enemies = []
            for line in self.candidates_text.get("1.0", "end").splitlines():
                if line.strip():
                    enemy_id, weight = line.split(",", 1); enemies.append({"enemy_id": enemy_id.strip(), "weight": float(weight.strip())})
        except (ValueError, TypeError):
            messagebox.showerror("入力エラー", "確率・歩数・敵候補を確認してください。敵候補は enemy_id,weight の形式です。", parent=self.root); return
        kind = self.event_vars["action"].get() or "add_party_character"; target = self.event_vars["target_id"].get().strip()
        action = {"type": kind}
        target_key = {"add_party_character": "character_id", "enter_ending": "ending_id"}.get(kind)
        if target_key: action[target_key] = target
        if kind in ("force_battle", "random_battle"):
            action["battle"] = {"enemies": enemies, "base_chance_percent": base, "step_interval": interval,
                                 "step_increase_percent": increase, "heal_after_battle": self.event_vars["heal_after_battle"].get()}
        e.update(id=self.event_vars["id"].get().strip(), trigger=self.event_vars["trigger"].get(), conditions=[], actions=[action])
        self._refresh_events(); self.update_json(); self.status.set(f"イベント {e['id']} を反映しました。")

    def delete_event(self):
        sel = self.event_list.curselection()
        if sel: self.data["events"].pop(sel[0]); self.current_event = None; self._refresh_events(); self.update_json()

    def simulate_probability(self):
        try:
            steps = max(0, int(self.sim_steps.get())); base = float(self.event_vars["base_chance"].get() or 0)
            interval = max(1, int(self.event_vars["step_interval"].get() or 1)); increase = float(self.event_vars["step_increase"].get() or 0)
        except ValueError:
            self.prob_result.set("歩数と確率は数値で入力してください。"); return
        probability = min(100.0, base + (steps // interval) * increase)
        self.prob_result.set(f"{steps}歩時点の1回あたりの発生確率: {probability:g}%（{interval}歩ごとに +{increase:g}%、上限100%）")

    def pick_tile_asset(self):
        path = filedialog.askopenfilename(title="地形アセットを選択", parent=self.root)
        if path:
            terrain = self.terrain_var.get(); self.data["stage"].setdefault("terrain_assets", {})[terrain] = path
            self.tile_asset_label.set(Path(path).name); self.draw_stage(); self.update_json()

    def pick_background(self):
        path = filedialog.askopenfilename(title="背景アセットを選択", parent=self.root)
        if path: self.data["stage"]["background_asset"] = path; self.update_json(); self.stage_hint.set(f"背景アセット: {path}")

    def paint_tile(self, event):
        stage = self.data["stage"]; w, h = stage["width"], stage["height"]
        cw = max(1, self.stage_canvas.winfo_width() / w); ch = max(1, self.stage_canvas.winfo_height() / h)
        x, y = int(event.x / cw), int(event.y / ch)
        if not (0 <= x < w and 0 <= y < h): return
        tile = stage["tiles"][y*w+x]; tile["terrain"] = self.terrain_var.get()
        tile["asset"] = stage.get("terrain_assets", {}).get(tile["terrain"], "")
        self.draw_stage(); self.update_json()

    def draw_stage(self):
        if not hasattr(self, "stage_canvas"): return
        c = self.stage_canvas; c.delete("all"); stage = self.data["stage"]
        w, h = stage.get("width", 12), stage.get("height", 8)
        cw, ch = max(1, c.winfo_width()/w), max(1, c.winfo_height()/h)
        for tile in stage.get("tiles", []):
            x, y = tile["x"], tile["y"]; x1, y1 = x*cw, y*ch
            terrain = tile.get("terrain", "草地"); color = TERRAIN.get(terrain, TERRAIN["草地"])
            c.create_rectangle(x1, y1, x1+cw, y1+ch, fill=color, outline="#18202b", width=2)
            asset = tile.get("asset", "")
            label = Path(asset).name[:12] if asset else terrain
            c.create_text(x1+cw/2, y1+ch/2, text=label, fill=TEXT, font=("TkDefaultFont", 8))

    def _pick_asset(self, variable):
        path = filedialog.askopenfilename(title="Unityアセットを選択", parent=self.root)
        if path: variable.set(path)

    def update_json(self):
        if hasattr(self, "json_view"):
            self.json_view.delete("1.0", "end"); self.json_view.insert("1.0", json.dumps(self.data, ensure_ascii=False, indent=2))

    def save_file(self):
        self.commit_character() if self.current_character else None
        self.commit_event() if self.current_event else None
        path = filedialog.asksaveasfilename(title="コンテンツJSONを保存", defaultextension=".json", initialfile="content-project.json", filetypes=[("JSON", "*.json")], parent=self.root)
        if not path: return
        try: Path(path).write_text(json.dumps(self.data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        except OSError as exc: messagebox.showerror("保存エラー", str(exc), parent=self.root); return
        self.status.set(f"保存しました: {path}")

    def open_file(self):
        path = filedialog.askopenfilename(title="コンテンツJSONを開く", filetypes=[("JSON", "*.json")], parent=self.root)
        if path: self.load(Path(path))

    def load(self, path: Path):
        try:
            value = json.loads(path.read_text(encoding="utf-8"))
            if not isinstance(value, dict) or value.get("schema") != "to.unity.content.v1": raise ValueError("対応していないschemaです。")
            value.setdefault("characters", []); value.setdefault("events", []); value.setdefault("stage", {})
            self.data = value; self._new_stage(); self.current_character = None; self.current_event = None
            self._refresh_all(); self.status.set(f"読み込みました: {path}")
        except (OSError, json.JSONDecodeError, ValueError, KeyError) as exc:
            messagebox.showerror("読み込みエラー", str(exc), parent=self.root)


def main():
    import argparse
    parser = argparse.ArgumentParser(description="To Unity Workbench content editor")
    parser.add_argument("--project", type=Path, help="初期表示するcontent JSON")
    args = parser.parse_args()
    root = tk.Tk(); ContentEditor(root, args.project); root.mainloop()


if __name__ == "__main__":
    main()
