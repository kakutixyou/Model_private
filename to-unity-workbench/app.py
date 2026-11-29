"""To Unity Workbench desktop entry point."""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, simpledialog, ttk
from tkinter.font import nametofont

sys.path.insert(0, str(Path(__file__).resolve().parent / "backend"))

from workbench_core import automation as unity
from workbench_core import history, research, rpg_map, stages

BG = "#11151e"
PANEL = "#1a202d"
FIELD = "#101620"
TEXT = "#eef2fc"
MUTED = "#aab7cc"
ACCENT = "#9de6cd"
BORDER = "#313d52"
ERROR = "#ffb2a9"


class Workbench:
    def __init__(self, root: tk.Tk):
        self.root = root
        self.project = tk.StringVar()
        self.editor = tk.StringVar()
        self.namespace = tk.StringVar()
        self.prefab = tk.BooleanVar(value=True)
        self.version = tk.StringVar(value="Unity Hubで作成した3Dプロジェクトを選択")
        self.summary = tk.StringVar()
        self.status = tk.StringVar()
        self.process: subprocess.Popen | None = None
        self.last_log: Path | None = None
        self.plan: unity.Plan | None = None
        self.spec_paths = stages.TEMPLATE_SPECS.copy()
        self.spec_label = tk.StringVar(value="同梱の3ステージ見本")
        self.snapshot_dir: Path | None = None
        self.snapshot_label = tk.StringVar(value="照合するToスナップショットは未選択")
        self.templates = unity.list_templates()
        self.title_ids = {unity.TITLES[template["template_id"]]: template["template_id"]
                          for template in self.templates}
        self.template = tk.StringVar(value=next(iter(self.title_ids)))
        root.title("To Unity Workbench")
        root.geometry("1120x760")
        root.minsize(940, 690)
        root.configure(bg=BG)
        root.protocol("WM_DELETE_WINDOW", self.close)
        self.style()
        self.build()
        for variable in (self.template, self.namespace, self.prefab):
            variable.trace_add("write", self.refresh)
        self.refresh()

    def style(self):
        default = nametofont("TkDefaultFont")
        default.configure(size=10)
        style = ttk.Style()
        style.theme_use("clam")
        style.configure(".", background=PANEL, foreground=TEXT, bordercolor=BORDER,
                        troughcolor=FIELD, arrowcolor=MUTED, font=default)
        style.configure("Base.TFrame", background=BG)
        style.configure("TLabel", padding=0)
        style.configure("Muted.TLabel", foreground=MUTED)
        style.configure("Header.TLabel", background=BG, font=(default.actual("family"), 26, "bold"))
        style.configure("Section.TLabel", font=(default.actual("family"), 13, "bold"))
        style.configure("Status.TLabel", background=BG, foreground=ACCENT)
        style.configure("Error.TLabel", background=BG, foreground=ERROR)
        style.configure("TButton", padding=(12, 8), background="#293549")
        style.map("TButton", background=[("active", "#3c4b62"), ("disabled", PANEL)],
                  foreground=[("disabled", MUTED)])
        style.configure("Primary.TButton", background=ACCENT, foreground=BG)
        style.map("Primary.TButton", background=[("active", "#c0f4e4"), ("disabled", PANEL)],
                  foreground=[("disabled", MUTED)])
        style.configure("TEntry", padding=8, fieldbackground=FIELD, insertcolor=TEXT)
        style.configure("TCombobox", padding=8, fieldbackground=FIELD)
        style.map("TCombobox", fieldbackground=[("readonly", FIELD)],
                  selectbackground=[("readonly", FIELD)], selectforeground=[("readonly", TEXT)])
        style.configure("TNotebook", tabmargins=(0, 0, 0, 0))
        style.configure("TNotebook.Tab", padding=(14, 8))
        style.map("TNotebook.Tab", background=[("selected", "#293549")])

    def build(self):
        frame = ttk.Frame(self.root, style="Base.TFrame", padding=24)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(1, weight=1)
        frame.rowconfigure(1, weight=1)
        ttk.Label(frame, text="To Unity Workbench", style="Header.TLabel").grid(
            row=0, column=0, columnspan=2, sticky="w", pady=(0, 19))

        controls = ttk.Frame(frame, padding=18)
        controls.grid(row=1, column=0, sticky="ns", padx=(0, 14))
        controls.columnconfigure(0, weight=1)
        ttk.Label(controls, text="テンプレート", style="Section.TLabel").grid(row=0, columnspan=2, sticky="w")
        ttk.Combobox(controls, textvariable=self.template, values=list(self.title_ids),
                     state="readonly", width=24).grid(row=1, columnspan=2, sticky="ew", pady=(8, 12))
        ttk.Label(controls, text="名前空間（省略可）").grid(row=2, columnspan=2, sticky="w")
        ttk.Entry(controls, textvariable=self.namespace, width=24).grid(
            row=3, columnspan=2, sticky="ew", pady=(5, 9))
        self.prefab_check = ttk.Checkbutton(controls, text="一括Prefab化ツールを含める", variable=self.prefab)
        self.prefab_check.grid(
            row=4, columnspan=2, sticky="w", pady=(0, 17))
        ttk.Separator(controls).grid(row=5, columnspan=2, sticky="ew", pady=(0, 14))
        ttk.Label(controls, text="Unityプロジェクト", style="Section.TLabel").grid(row=6, columnspan=2, sticky="w")
        self.path_row(controls, 7, self.project, self.pick_project)
        ttk.Label(controls, textvariable=self.version, style="Muted.TLabel", wraplength=280).grid(
            row=8, columnspan=2, sticky="w", pady=(0, 13))
        ttk.Label(controls, text="Unity Editorの実行ファイル").grid(row=9, columnspan=2, sticky="w")
        self.path_row(controls, 10, self.editor, self.pick_editor)
        self.run_button = ttk.Button(controls, text="シーン・Prefabを自動生成",
                                     style="Primary.TButton", command=lambda: self.apply(True))
        self.run_button.grid(row=11, columnspan=2, sticky="ew", pady=(12, 7))
        self.install_button = ttk.Button(controls, text="生成ファイルを配置", command=lambda: self.apply(False))
        self.install_button.grid(row=12, columnspan=2, sticky="ew", pady=(0, 7))
        self.export_button = ttk.Button(controls, text="生成ファイルをZIPで保存", command=self.export)
        self.export_button.grid(row=13, columnspan=2, sticky="ew")
        ttk.Label(controls, text="自動生成の前に対象プロジェクトを\nUnity Editorで閉じてください。",
                  style="Muted.TLabel", justify="left").grid(row=14, columnspan=2, sticky="w", pady=(13, 0))

        preview = ttk.Frame(frame, padding=16)
        preview.grid(row=1, column=1, sticky="nsew")
        preview.columnconfigure(0, weight=1)
        preview.rowconfigure(2, weight=1)
        ttk.Label(preview, text="生成プレビュー", style="Section.TLabel").grid(row=0, sticky="w")
        ttk.Label(preview, textvariable=self.summary, style="Muted.TLabel",
                  wraplength=500, justify="left").grid(row=1, sticky="w", pady=(5, 12))
        self.tabs = ttk.Notebook(preview)
        self.tabs.grid(row=2, sticky="nsew")
        files_tab = ttk.Frame(self.tabs, padding=7)
        files_tab.columnconfigure(0, weight=1)
        files_tab.rowconfigure(1, weight=1)
        self.tabs.add(files_tab, text="生成ファイル")
        self.files = ttk.Combobox(files_tab, state="readonly", width=32)
        self.files.grid(row=0, sticky="ew", pady=(0, 8))
        self.files.bind("<<ComboboxSelected>>", self.show_source)
        self.source = self.text_panel(files_tab, 1, wrap="none")
        output_tab = ttk.Frame(self.tabs, padding=7)
        output_tab.rowconfigure(0, weight=1)
        output_tab.columnconfigure(0, weight=1)
        self.tabs.add(output_tab, text="生成先")
        self.outputs = self.text_panel(output_tab, 0)
        self.log_tab = ttk.Frame(self.tabs, padding=7)
        self.log_tab.rowconfigure(0, weight=1)
        self.log_tab.columnconfigure(0, weight=1)
        self.tabs.add(self.log_tab, text="実行ログ")
        self.log = self.text_panel(self.log_tab, 0)
        self.log_button = ttk.Button(self.log_tab, text="ログフォルダーを開く", command=self.open_log, state="disabled")
        self.log_button.grid(row=1, column=0, sticky="w", pady=(8, 0))
        self.stop_button = ttk.Button(self.log_tab, text="実行を中止", command=self.stop_unity, state="disabled")
        self.stop_button.grid(row=1, column=0, sticky="e", pady=(8, 0))
        research_tab = ttk.Frame(self.tabs, padding=14)
        self.tabs.add(research_tab, text="ステージ設定・公開前調査")
        ttk.Label(research_tab, text="配置図JSON", style="Section.TLabel").grid(row=0, sticky="w")
        ttk.Label(research_tab, textvariable=self.spec_label, wraplength=450).grid(row=1, sticky="w", pady=(5, 8))
        spec_actions = ttk.Frame(research_tab)
        spec_actions.grid(row=2, sticky="w")
        self.spec_button = ttk.Button(spec_actions, text="ステージJSONを選択", command=self.pick_spec)
        self.spec_button.pack(side="left")
        self.rpg_button = ttk.Button(spec_actions, text="ツクールのマップを変換", command=self.import_rpg)
        self.rpg_button.pack(side="left", padx=(8, 0))
        ttk.Label(research_tab, text="Toの保存ページ", style="Section.TLabel").grid(row=3, sticky="w", pady=(17, 0))
        ttk.Label(research_tab, textvariable=self.snapshot_label, wraplength=450).grid(row=4, sticky="w", pady=(5, 8))
        ttk.Button(research_tab, text="web_snapshotsを選択", command=self.pick_snapshots).grid(row=5, sticky="w")
        self.report_button = ttk.Button(research_tab, text="公開前の調査メモを保存", command=self.save_report)
        self.report_button.grid(row=6, sticky="w", pady=(14, 0))
        ttk.Label(research_tab, text="タイトル・キャラ名の候補と、商標・特許の検索先をHTMLにまとめます。",
                  style="Muted.TLabel", wraplength=420).grid(row=7, sticky="w", pady=(9, 0))
        self.status_label = ttk.Label(frame, textvariable=self.status, style="Status.TLabel", wraplength=850)
        self.status_label.grid(row=2, columnspan=2, sticky="w", pady=(13, 0))

    def path_row(self, frame, row, variable, command):
        ttk.Entry(frame, textvariable=variable, width=25, state="readonly").grid(row=row, column=0, sticky="ew", pady=(5, 7))
        ttk.Button(frame, text="参照", command=command).grid(row=row, column=1, padx=(6, 0), pady=(5, 7))

    def text_panel(self, parent, row, *, wrap="word"):
        body = ttk.Frame(parent)
        body.grid(row=row, column=0, sticky="nsew")
        body.rowconfigure(0, weight=1)
        body.columnconfigure(0, weight=1)
        view = tk.Text(body, width=30, height=8, wrap=wrap, bg=FIELD, fg=TEXT,
                       font="TkFixedFont", padx=12, pady=10, borderwidth=0,
                       highlightthickness=1, highlightcolor=ACCENT, highlightbackground=BORDER,
                       selectbackground="#325575", relief="flat", state="disabled")
        bar = ttk.Scrollbar(body, command=view.yview)
        view.configure(yscrollcommand=bar.set)
        view.grid(row=0, column=0, sticky="nsew")
        bar.grid(row=0, column=1, sticky="ns")
        if wrap == "none":
            horizontal = ttk.Scrollbar(body, orient="horizontal", command=view.xview)
            view.configure(xscrollcommand=horizontal.set)
            horizontal.grid(row=1, column=0, sticky="ew")
        return view

    @staticmethod
    def fill(widget, value, *, end=False):
        widget.configure(state="normal")
        widget.delete("1.0", "end")
        widget.insert("1.0", value)
        if end:
            widget.see("end")
        widget.configure(state="disabled")

    def notify(self, value, *, error=False):
        self.status.set(value)
        self.status_label.configure(style="Error.TLabel" if error else "Status.TLabel")

    def sync_buttons(self):
        available = self.plan is not None and self.process is None
        is_stage = self.title_ids[self.template.get()] in self.spec_paths
        self.prefab_check.configure(state="disabled" if is_stage else "normal")
        self.spec_button.configure(state="normal" if is_stage and self.process is None else "disabled")
        can_convert = self.title_ids[self.template.get()] in (stages.ID, stages.VILLAGE_ID)
        self.rpg_button.configure(state="normal" if can_convert and self.process is None else "disabled")
        self.report_button.configure(state="normal" if available and is_stage else "disabled")
        self.export_button.configure(state="normal" if available else "disabled")
        valid_project = available and bool(self.project.get())
        self.install_button.configure(state="normal" if valid_project else "disabled")
        self.run_button.configure(state="normal" if valid_project and self.editor.get() else "disabled")

    def refresh(self, *_):
        template_id = self.title_ids[self.template.get()]
        try:
            spec_path = self.spec_paths.get(template_id)
            self.spec_label.set(spec_path.name if spec_path else "設定を使うテンプレートを選択")
            self.plan = unity.make_plan(template_id, self.namespace.get(), self.prefab.get(), spec_path)
        except (ValueError, OSError) as exc:
            self.plan = None
            self.summary.set(str(exc))
            self.files.configure(values=())
            self.files.set("")
            self.fill(self.source, "")
            self.fill(self.outputs, "")
        else:
            names = [path.removeprefix(unity.ASSET_ROOT + "/") for path in self.plan.sources]
            self.files.configure(values=names)
            self.files.set(names[0])
            self.show_source()
            scenes = sum(path.endswith(".unity") for path in self.plan.outputs)
            prefabs = sum(path.endswith(".prefab") for path in self.plan.outputs)
            self.summary.set(f"{self.plan.namespace}  ·  ファイル {len(names)}件  ·  シーン {scenes}件  ·  Prefab {prefabs}件")
            self.fill(self.outputs, "Unityが作成するアセット\n\n" + "\n".join(self.plan.outputs) +
                      "\n\n生成ファイルの配置先\n\n" + "\n".join(self.plan.sources))
        self.sync_buttons()

    def show_source(self, *_):
        if self.plan is not None:
            self.fill(self.source, self.plan.sources.get(f"{unity.ASSET_ROOT}/{self.files.get()}", ""))

    def pick_project(self):
        path = filedialog.askdirectory(title="Unityプロジェクトのルートを選択", parent=self.root)
        if not path:
            return
        try:
            project, version = unity.project_info(path)
        except (ValueError, OSError) as exc:
            self.notify(str(exc), error=True)
            return
        self.project.set(str(project))
        self.version.set(f"プロジェクトのUnityバージョン  {version}")
        self.editor.set(unity.discover_editor(version))
        self.sync_buttons()
        self.notify("プロジェクトを確認しました。" if self.editor.get()
                    else "自動生成する場合は、同じバージョンのUnity Editorを指定してください。")

    def pick_editor(self):
        path = filedialog.askopenfilename(title="Unity Editorの実行ファイルを選択", parent=self.root)
        if not path:
            return
        try:
            self.editor.set(str(unity.verify_editor(path)))
        except ValueError as exc:
            self.notify(str(exc), error=True)
        self.sync_buttons()

    def pick_spec(self):
        value = filedialog.askopenfilename(title="ステージJSONを選択", filetypes=[("JSON", "*.json")], parent=self.root)
        if not value:
            return
        path = Path(value)
        template_id = self.title_ids[self.template.get()]
        try:
            spec = stages.read_spec(path)
            if spec.get("mode") != (None if template_id == stages.ID else template_id):
                raise ValueError("テンプレートとステージJSONのモードが一致していません。")
        except (OSError, ValueError) as exc:
            self.notify(str(exc), error=True)
            return
        self.spec_paths[template_id] = path
        self.refresh()
        self.notify("ステージの配置図を確認しました。")

    def import_rpg(self):
        files = filedialog.askopenfilenames(title="ツクールMV/MZの MapNNN.json を選択",
                                           filetypes=[("JSON", "*.json")], parent=self.root)
        if not files:
            return
        rules = filedialog.askopenfilename(title="タイルID対応表を選択", filetypes=[("JSON", "*.json")],
                                           parent=self.root)
        if not rules:
            return
        title = simpledialog.askstring("ゲーム名", "変換後のゲーム名を入力", parent=self.root)
        if title is None:
            return
        template_id = self.title_ids[self.template.get()]
        try:
            spec, diagnostics = rpg_map.convert([Path(path) for path in sorted(files)], Path(rules), title,
                                               template_id == stages.VILLAGE_ID)
        except (ValueError, OSError) as exc:
            self.notify(str(exc), error=True)
            return
        output = filedialog.asksaveasfilename(title="変換したステージJSONを保存",
                                              defaultextension=".json", initialfile="imported-stages.json",
                                              filetypes=[("JSON", "*.json")], parent=self.root)
        if not output:
            return
        path = Path(output)
        if path.resolve() in {Path(item).resolve() for item in [*files, rules]}:
            self.notify("入力に使ったマップや対応表には上書きできません。", error=True)
            return
        try:
            path.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError as exc:
            self.notify(str(exc), error=True)
            return
        self.spec_paths[template_id] = path
        self.refresh()
        ignored = sum(len(item["ignored_event_names"]) for item in diagnostics)
        self.notify(f"{len(spec['stages'])}マップを変換しました。変換対象外のイベント {ignored}件。")

    def pick_snapshots(self):
        value = filedialog.askdirectory(title="Toのbackend/data/web_snapshotsを選択", parent=self.root)
        if value:
            self.snapshot_dir = Path(value)
            self.snapshot_label.set(value)

    def save_report(self):
        value = filedialog.asksaveasfilename(title="調査メモを保存", defaultextension=".html",
                                            initialfile="unity-name-review.html", filetypes=[("HTML", "*.html")],
                                            parent=self.root)
        if not value:
            return
        try:
            report = research.check_project(stages.read_spec(self.spec_paths[self.title_ids[self.template.get()]]), self.snapshot_dir)
            Path(value).write_text(research.review_html(report), encoding="utf-8")
        except (ValueError, OSError) as exc:
            self.notify(str(exc), error=True)
            return
        self.notify(f"ブラウザで開ける調査メモを保存しました。{value}")

    def export(self):
        plan = self.plan
        if plan is None:
            return
        path = filedialog.asksaveasfilename(title="生成ファイルのZIPを保存", defaultextension=".zip",
                                           initialfile=f"{plan.namespace}-unity.zip",
                                           filetypes=[("ZIP", "*.zip")], parent=self.root)
        if path:
            try:
                unity.export_zip(plan, Path(path))
                self.notify(f"ZIPを保存しました。{path}")
            except OSError as exc:
                self.notify(str(exc), error=True)

    def apply(self, run_editor):
        plan = self.plan
        if self.process is not None or plan is None:
            return
        try:
            project, _ = unity.project_info(self.project.get())
            editor = unity.verify_editor(self.editor.get()) if run_editor else None
            installed = unity.install_sources(plan, project)
            if editor is None:
                message = "ファイルを配置しました。" if installed else "同じファイルが配置済みです。"
                self.notify(message + " Unityの Tools → To → Workbench を開いてください。")
                return
            self.process, self.last_log = unity.start_unity(editor, project, plan)
        except (ValueError, OSError) as exc:
            self.notify(str(exc), error=True)
            return
        self.log_button.configure(state="normal")
        self.stop_button.configure(state="normal")
        self.tabs.select(self.log_tab)
        self.notify("UnityでC#をコンパイルし、シーンとPrefabを生成しています。")
        self.sync_buttons()
        self.poll(project, plan)

    def poll(self, project, plan):
        if self.process is None or self.last_log is None:
            return
        result = self.process.poll()
        try:
            log = unity.log_tail(self.last_log)
        except OSError as exc:
            log = str(exc)
        self.fill(self.log, log or f"Unityのログを待っています。\n{self.last_log}", end=True)
        if result is None:
            self.root.after(600, self.poll, project, plan)
            return
        self.process = None
        self.stop_button.configure(state="disabled")
        self.sync_buttons()
        try:
            missing = unity.missing_outputs(plan, project)
        except OSError as exc:
            self.notify(str(exc), error=True)
            return
        if result != 0:
            self.notify(f"Unityが終了コード {result} を返しました。実行ログを確認してください。", error=True)
        elif missing:
            self.notify(f"出力を確認できませんでした。{missing[0]}", error=True)
        else:
            self.notify(f"生成済みのシーンとPrefabを確認しました。{plan.first_scene}")

    def stop_unity(self):
        if self.process is None or self.process.poll() is not None:
            return
        if messagebox.askyesno("Unityの実行を中止",
                               "実行中の処理を中止しますか？生成途中のファイルが残る場合があります。",
                               parent=self.root):
            try:
                self.process.terminate()
                self.stop_button.configure(state="disabled")
            except OSError as exc:
                self.notify(str(exc), error=True)

    def open_log(self):
        if self.last_log is None:
            return
        folder = self.last_log.parent
        try:
            if sys.platform == "win32":
                os.startfile(folder)
            else:
                subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", str(folder)])
        except OSError as exc:
            self.notify(str(exc), error=True)

    def close(self):
        if self.process is not None:
            messagebox.showinfo("Unityが実行中", "Unityが終了するまで実行ログを確認できます。", parent=self.root)
            return
        self.root.destroy()


def main() -> int:
    parser = argparse.ArgumentParser(description="To Unity Workbench")
    actions = parser.add_mutually_exclusive_group()
    actions.add_argument("--list", action="store_true", help="テンプレート一覧をJSONで出力")
    actions.add_argument("--preview", choices=unity.TITLES, help="テンプレートのプレビューをJSONで出力")
    actions.add_argument("--review", type=Path, metavar="HTML", help="公開前の調査メモをHTMLで保存")
    actions.add_argument("--import-rpg-map", type=Path, nargs="+", metavar="MAP", help="MV/MZのMapNNN.jsonを変換")
    parser.add_argument("--spec", type=Path, help="ステージ配置図JSON")
    parser.add_argument("--tile-rules", type=Path, help="ツクールのタイル対応表JSON")
    parser.add_argument("--output", type=Path, help="変換したステージJSONの保存先")
    parser.add_argument("--title", default="Imported Village", help="変換後のゲーム名")
    parser.add_argument("--adventure", action="store_true", help="暮らしRPGの追加イベントを使わず通常ステージへ変換")
    parser.add_argument("--snapshots", type=Path, help="Toのweb_snapshotsフォルダー")
    parser.add_argument("--name", default="", help="プレビューに使う名前空間")
    parser.add_argument("--without-prefab-tool", action="store_true")
    args = parser.parse_args()
    if args.list:
        print(json.dumps(unity.list_templates(), ensure_ascii=True, indent=2))
    elif args.preview:
        try:
            plan = unity.make_plan(args.preview, args.name, not args.without_prefab_tool, args.spec)
        except (ValueError, OSError) as exc:
            parser.error(str(exc))
        print(json.dumps({
            "template_id": plan.template_id, "namespace": plan.namespace,
            "files": list(plan.sources), "outputs": plan.outputs,
        }, ensure_ascii=True, indent=2))
    elif args.review:
        try:
            report = research.check_project(stages.read_spec(args.spec or stages.DEFAULT_SPEC), args.snapshots)
            args.review.write_text(research.review_html(report), encoding="utf-8")
        except (ValueError, OSError) as exc:
            parser.error(str(exc))
    elif args.import_rpg_map:
        if not args.tile_rules or not args.output:
            parser.error("--import-rpg-map には --tile-rules と --output が必要です。")
        try:
            spec, diagnostics = rpg_map.convert(args.import_rpg_map, args.tile_rules, args.title, not args.adventure)
            with args.output.open("x", encoding="utf-8") as stream:
                json.dump(spec, stream, ensure_ascii=False, indent=2)
        except (ValueError, OSError) as exc:
            parser.error(str(exc))
        print(json.dumps(diagnostics, ensure_ascii=True, indent=2))
    else:
        root = tk.Tk()
        Workbench(root)
        root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
