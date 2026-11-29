"""Generate, deploy and run Unity sample scenes without a network service."""
from __future__ import annotations

import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path
from tempfile import TemporaryDirectory, mkdtemp
from zipfile import ZIP_DEFLATED, ZipFile

from tools.unity import UnityTool

from . import history, stages

ASSET_ROOT = "Assets/ToUnityWorkbench"
SCENE = f"{ASSET_ROOT}/Demo/WorkbenchDemo.unity"

TITLES = {
    history.ID: "時の回廊｜エリア別バトル",
    stages.VILLAGE_ID: "暮らし＋生き物育成RPG",
    stages.ID: "3Dステージ一括生成",
    "shooter_vertical": "縦シューティング",
    "shooter_horizontal": "横シューティング",
    "kart_racer": "カートレース",
    "slowlife_village": "スローライフの村",
}

SETUPS = {
    "shooter_vertical": ("ToShooterQuickSetup", "ToBullet", "ToEnemy"),
    "shooter_horizontal": ("ToShooterQuickSetup", "ToBullet", "ToEnemy"),
    "kart_racer": ("ToKartQuickSetup", "ToItemBox"),
    "slowlife_village": ("ToSlowLifeQuickSetup", "ToApplePickup", "ToVillagerNPC", "ToNoticeBoard"),
}


@dataclass
class Plan:
    template_id: str
    namespace: str
    sources: dict[str, str]
    stage_outputs: tuple[str, ...] = ()

    @property
    def first_scene(self) -> str:
        return next(path for path in self.outputs if path.endswith(".unity"))

    @property
    def outputs(self) -> tuple[str, ...]:
        if self.stage_outputs:
            return self.stage_outputs
        return (SCENE, *(f"{ASSET_ROOT}/Demo/Prefabs/{name}.prefab"
                         for name in SETUPS[self.template_id][1:]))


def list_templates() -> list[dict]:
    return [{
        "template_id": history.ID, "title": TITLES[history.ID], "genre": "area_rpg",
        "description": "エリア別の敵・会話・Prefab配置・シーン移動をJSONから生成",
        "default_project_name": "HistoryEncounterKit",
    }, {
        "template_id": stages.VILLAGE_ID, "title": TITLES[stages.VILLAGE_ID], "genre": "village_rpg",
        "description": "畑・住人・生き物とのコマンド戦・仲間集めを3Dで生成",
        "default_project_name": "VillageCreatureKit",
    }, {
        "template_id": stages.ID, "title": TITLES[stages.ID], "genre": "adventure",
        "description": "JSONの配置図から、キャラ・収集物・チェックポイント・ステージ遷移を生成",
        "default_project_name": "StageAdventureKit",
    }, *UnityTool.list_templates()["templates"]]


def make_plan(template_id: str, name: str = "", prefab_tool: bool = True,
              spec_path: Path | None = None) -> Plan:
    if template_id in stages.TEMPLATE_SPECS:
        name = name.strip()
        if name and not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]{0,63}", name):
            raise ValueError("名前空間は英字かアンダースコアで始め、64文字以内にしてください。")
        expected_mode = None if template_id == stages.ID else template_id
        default_name = {
            stages.ID: "StageAdventureKit",
            stages.VILLAGE_ID: "VillageCreatureKit",
            history.ID: "HistoryEncounterKit",
        }[template_id]
        namespace = f"To_{name}" if name else default_name
        spec = stages.read_spec(spec_path or stages.TEMPLATE_SPECS[template_id])
        if spec.get("mode") != expected_mode:
            raise ValueError("テンプレートとステージJSONのモードが一致していません。")
        sources, outputs = stages.make_sources(spec, ASSET_ROOT, namespace)
        return Plan(template_id, namespace, sources, outputs)
    result = UnityTool.preview_template(
        template_id, project_name=name.strip() or None,
        include_auto_prefab_generator=prefab_tool,
    )
    if result["status"] != "success":
        raise ValueError(result.get("message", "テンプレートIDが見つかりません。"))

    namespace = result["project_name"]
    sources = {}
    setup = SETUPS[template_id][0]
    for item in result["bundle"]["blueprint_files"]:
        path = item["path"]
        content = item["content"]
        if path.endswith("/" + setup + ".cs"):
            content = re.sub(r'^        \[MenuItem\(".*"\)\]\n', "", content, count=1, flags=re.M)
            content = re.sub(
                r'public static void QuickSetup\(\)\n        \{\n.*?\n\n',
                'internal static void QuickSetup(string prefabDir)\n        {\n',
                content, count=1, flags=re.S,
            )
            if "QuickSetup(string prefabDir)" not in content:
                raise ValueError("Quick Setupの形式に対応していません。")
            content = re.sub(
                r'^( +)(.*?PrefabUtility.SaveAsPrefabAsset\((.*)\));$',
                lambda m: (f'{m[1]}if ({m[2]} == null)\n{m[1]}    '
                           'throw new System.IO.IOException("Prefab save failed.");'
                           if m[2].startswith("PrefabUtility") else
                           f'{m[1]}{m[2]};\n{m[1]}if ({m[2].split()[1]} == null)\n{m[1]}    '
                           'throw new System.IO.IOException("Prefab save failed.");'),
                content, flags=re.M,
            )
        if path.endswith("/ToAutoPrefabGenerator.cs"):
            content = content.replace("Tools/To/Auto Prefab Generator", "Tools/To/Workbench/Auto Prefab Generator")
            content = content.replace("Assets/Prefabs/Generated", f"{ASSET_ROOT}/Generated")
            content = content.replace(
                "instance = (GameObject)PrefabUtility.InstantiatePrefab(go);",
                "if (PrefabUtility.IsPartOfPrefabAsset(go))\n"
                "                        instance = (GameObject)PrefabUtility.InstantiatePrefab(go);",
            )
            content = content.replace(
                "                    PrefabUtility.SaveAsPrefabAsset(instance, prefabPath);\n"
                "                    createdCount++;",
                "                    if (PrefabUtility.SaveAsPrefabAsset(instance, prefabPath) != null)\n"
                "                        createdCount++;",
            )
        if path.endswith("/ToKartController.cs"):
            content = content.replace(
                "            velocity.y = rb.velocity.y;\n            rb.velocity = velocity;",
                "#if UNITY_6000_0_OR_NEWER\n"
                "            velocity.y = rb.linearVelocity.y;\n            rb.linearVelocity = velocity;\n"
                "#else\n            velocity.y = rb.velocity.y;\n            rb.velocity = velocity;\n#endif",
            )
        if path.endswith("/ToSlowLifeQuickSetup.cs"):
            # Trigger events need a Rigidbody on at least one side of the interaction.
            content = content.replace("            col.isTrigger = true;",
                                      "            col.isTrigger = true;\n"
                                      "            obj.AddComponent<Rigidbody>().isKinematic = true;")
        if path.endswith("/ToInteractablePrefab.cs"):
            # The player already handles pointer clicks through its raycast.
            start = content.index("        private void OnMouseDown()")
            end = content.index("        public void TriggerByClick", start)
            content = content[:start] + content[end:]
        if path.endswith("/ToSlowLifePlayer.cs"):
            content = content.replace("clickRayDistance, interactableLayers)",
                                      "clickRayDistance, interactableLayers, QueryTriggerInteraction.Collide)")
        sources[f"{ASSET_ROOT}/{path.removeprefix('Assets/')}"] = content

    folder = Path(__file__).parent
    script = (folder / "ToWorkbenchSetup.cs.txt").read_text(encoding="utf-8")
    follow = ""
    if template_id == "kart_racer":
        position, rotation, size = "0f, 10f, -9f", "45f, 0f, 0f", "9"
        follow = (
            f'var follow = obj.AddComponent<{namespace}.Runtime.ToWorkbenchCamera>();\n'
            '                foreach (var candidate in scene.GetRootGameObjects())\n'
            '                {\n'
            '                    if (candidate.name != "ToKartPlayer") continue;\n'
            '                    follow.target = candidate.transform;\n'
            '                    follow.offset = obj.transform.position - candidate.transform.position;\n'
            '                    break;\n'
            '                }'
        )
        camera = (folder / "ToWorkbenchCamera.cs.txt").read_text(encoding="utf-8")
        sources[f"{ASSET_ROOT}/Scripts/ToWorkbenchCamera.cs"] = camera.replace("__NAMESPACE__", namespace)
    elif template_id == "slowlife_village":
        position, rotation, size = "0f, 13f, -12f", "52f, 0f, 0f", "9"
    else:
        position, rotation, size = "0f, 0f, -12f", "0f, 0f, 0f", "5.4"

    for token, value in {
        "__NAMESPACE__": namespace, "__SETUP__": setup, "__POSITION__": position,
        "__ROTATION__": rotation, "__SIZE__": size, "__FOLLOW__": follow,
    }.items():
        script = script.replace(token, value)
    sources[f"{ASSET_ROOT}/Editor/ToWorkbenchSetup.cs"] = script
    return Plan(template_id, namespace, sources)


def project_info(value: str) -> tuple[Path, str]:
    if not value.strip():
        raise ValueError("Unityプロジェクトのフォルダーを選択してください。")
    root = Path(value).expanduser().resolve()
    version_file = root / "ProjectSettings/ProjectVersion.txt"
    assets = root / "Assets"
    if not version_file.is_file() or not assets.is_dir() or assets.resolve() != assets:
        raise ValueError("AssetsとProjectSettingsを含むUnityプロジェクトのルートを選択してください。")
    match = re.search(r"^m_EditorVersion:\s*(\S+)", version_file.read_text(encoding="utf-8-sig"), re.M)
    if not match:
        raise ValueError("ProjectVersion.txtからUnityのバージョンを読み取れません。")
    return root, match[1]


def discover_editor(version: str) -> str:
    if not re.fullmatch(r"[A-Za-z0-9.]+", version):
        return ""
    program_files = Path(os.environ.get("ProgramFiles", "C:/Program Files"))
    candidates = [
        program_files / "Unity/Hub/Editor" / version / "Editor/Unity.exe",
        Path("/Applications/Unity/Hub/Editor") / version / "Unity.app/Contents/MacOS/Unity",
        Path.home() / "Unity/Hub/Editor" / version / "Editor/Unity",
    ]
    return next((str(path) for path in candidates if path.is_file()), "")


def verify_editor(value: str) -> Path:
    if not value.strip():
        raise ValueError("Unity Editorの実行ファイルを選択してください。")
    editor = Path(value).expanduser().resolve()
    if editor.name.casefold() not in ("unity", "unity.exe") or not editor.is_file():
        raise ValueError("Unity HubではなくUnity.exe（macOS/LinuxではUnity）を指定してください。")
    return editor


def export_zip(plan: Plan, destination: Path) -> None:
    # A detached archive contains exactly the sources shown in the preview.
    with TemporaryDirectory(prefix=".to-export-", dir=destination.parent) as temp:
        staged = Path(temp) / "sources.zip"
        with ZipFile(staged, "w", compression=ZIP_DEFLATED) as archive:
            for path, source in plan.sources.items():
                archive.writestr(path, source.encode("utf-8"))
        staged.replace(destination)


def install_sources(plan: Plan, project: Path) -> bool:
    dest = project / ASSET_ROOT
    if dest.exists() or dest.is_symlink():
        # Exact re-apply is harmless. Any local changes or different template stop the operation.
        if dest.is_dir() and dest.resolve() == dest:
            scripts = {str(path.relative_to(project).as_posix())
                       for path in dest.rglob("*.cs") if path.is_file()}
            expected_scripts = {path for path in plan.sources if path.endswith(".cs")}
            if scripts == expected_scripts and all(
                (project / path).is_file() and (project / path).resolve() == project / path
                and (project / path).read_bytes() == source.encode("utf-8")
                for path, source in plan.sources.items()
            ):
                return False
        raise FileExistsError(f"{ASSET_ROOT} に別のテンプレートまたは編集済みファイルがあります。")

    if (project / (ASSET_ROOT + ".meta")).exists():
        raise FileExistsError(f"{ASSET_ROOT}.meta が残っています。")
    with TemporaryDirectory(prefix=".to-workbench-", dir=project) as temp:
        staged = Path(temp) / "ToUnityWorkbench"
        for relative, source in plan.sources.items():
            path = staged / Path(relative).relative_to(ASSET_ROOT)
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(source.encode("utf-8"))
        staged.rename(dest)
    return True


def start_unity(editor: Path, project: Path, plan: Plan) -> tuple[subprocess.Popen, Path]:
    log_root = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "ToUnityWorkbench" / "logs"
    log_root.mkdir(parents=True, exist_ok=True)
    log = Path(mkdtemp(prefix="run-", dir=log_root)) / "Unity.log"
    method = f"{plan.namespace}.EditorTools.ToWorkbenchSetup.CreateDemo"
    flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    process = subprocess.Popen([
        str(editor), "-batchmode", "-quit", "-projectPath", str(project),
        "-executeMethod", method, "-logFile", str(log),
    ], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
       creationflags=flags)
    return process, log


def missing_outputs(plan: Plan, project: Path) -> list[str]:
    return [path for path in plan.outputs
            if not (project / path).is_file() or (project / path).stat().st_size == 0]


def log_tail(path: Path) -> str:
    if not path.is_file():
        return ""
    with path.open("rb") as stream:
        stream.seek(max(0, path.stat().st_size - 24_000))
        return stream.read().decode("utf-8", errors="replace")
