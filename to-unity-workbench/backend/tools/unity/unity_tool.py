"""Unity template discovery and preview for To chat and tool dispatch."""
from __future__ import annotations

import re
import unicodedata
from typing import Any


class UnityTool:
    """Match specific Unity template requests and delegate to the installed builder."""

    SLASH_COMMANDS = ("/unity",)
    _ALIASES = {
        "shooter_vertical": ("縦シューティング", "縦スクロールシューティング", "縦stg"),
        "shooter_horizontal": ("横シューティング", "横スクロールシューティング", "横stg"),
        "kart_racer": ("カートレース", "カートレーサー"),
        "slowlife_village": ("スローライフ", "スローライフの村", "村づくり"),
    }
    _TOPIC = re.compile(
        r"unity(?:で(?:使う|動く)?|の|[ \t]+)"
        r"(?P<genre>[^\s、。!?]{1,40}?)"
        r"(?:の)?(?:ゲーム)?(?:の)?(?:土台|雛形|ひな形|テンプレート)"
        r"(?:を)?(?:作って|作ってください|生成して|生成してください|プレビューして|見せて)"
        r"[。!]*"
    )
    _LIST = re.compile(r"unity(?:の|で使える)[ \t]*テンプレート(?:の)?一覧(?:を(?:見せて|出して|表示して|教えて))?[。!]*")
    _PROJECT_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,63}")

    @classmethod
    def _template_id(cls, value: str) -> str | None:
        for template_id, aliases in cls._ALIASES.items():
            if value == template_id or value in aliases:
                return template_id
        return None

    @classmethod
    def extract_request(cls, message: str) -> dict[str, str] | None:
        """Return a read-only request for explicit commands or clear chat phrasing."""
        if not isinstance(message, str) or len(message) > 512:
            return None
        normalized = unicodedata.normalize("NFKC", message).strip().casefold()
        tokens = normalized.split()
        if not tokens:
            return None

        if tokens[0] == "/unity":
            if len(tokens) == 1 or tokens[1:] == ["list"]:
                return {"action": "list"}
            if len(tokens) == 3 and tokens[1] == "preview":
                return {"action": "preview", "template_id": cls._template_id(tokens[2]) or tokens[2]}
            return {"action": "help"}

        if cls._LIST.fullmatch(normalized):
            return {"action": "list"}
        match = cls._TOPIC.fullmatch(normalized)
        if match and (template_id := cls._template_id(match["genre"])):
            return {"action": "preview", "template_id": template_id}
        return None

    @classmethod
    def can_fast_route(
        cls, message: str, msg_lower: str, cache: dict[str, Any], context: dict[str, Any]
    ) -> tuple[bool, str]:
        """Use the same routing hook signature as GagTool."""
        if isinstance(context, dict) and (context.get("is_code") or context.get("has_html")):
            return False, ""
        request = cls.extract_request(message)
        if request is None:
            return False, ""
        if isinstance(context, dict):
            context["unity_request"] = request
        return True, f"unity_fast_route(action={request['action']})"

    @staticmethod
    def list_templates() -> dict[str, Any]:
        from api.services.unity_template_builder import list_unity_templates

        return {"status": "success", "templates": list_unity_templates()}

    @classmethod
    def preview_template(
        cls,
        template_id: str,
        *,
        project_name: str | None = None,
        include_auto_prefab_generator: bool = True,
    ) -> dict[str, Any]:
        """Return generated files in memory for display or a later explicit apply."""
        from api.services.unity_template_builder import TEMPLATES, build_unity_template_bundle

        if not isinstance(template_id, str) or template_id not in TEMPLATES:
            return {
                "status": "error", "error": "UNKNOWN_TEMPLATE",
                "available_template_ids": list(TEMPLATES),
            }
        if project_name is not None and (
            not isinstance(project_name, str) or not cls._PROJECT_NAME.fullmatch(project_name)
        ):
            return {
                "status": "error", "error": "INVALID_PROJECT_NAME",
                "message": "英字かアンダースコアで始まる64文字以内の英数字・アンダースコアを指定してください。",
            }
        if type(include_auto_prefab_generator) is not bool:
            return {"status": "error", "error": "INVALID_PREFAB_OPTION"}

        # Prefix explicit names so C# reserved words cannot become namespaces.
        # The default names come from the existing builder.
        bundle = build_unity_template_bundle(
            template_id,
            project_name=None if project_name is None else f"To_{project_name}",
            include_auto_prefab_generator=include_auto_prefab_generator,
        )
        files = bundle["blueprint_files"]
        return {
            "status": "success",
            "template_id": bundle["template_id"],
            "project_name": bundle["project_name"],
            "file_count": len(files),
            "files": [file["path"] for file in files],
            "written_files": [],
            "bundle": bundle,
        }

    @classmethod
    def handle_message(cls, message: str) -> dict[str, Any] | None:
        """Run a recognized chat command. Return None for other chat requests."""
        request = cls.extract_request(message)
        if request is None:
            return None
        if request["action"] == "list":
            return cls.list_templates()
        if request["action"] == "preview":
            return cls.preview_template(request["template_id"])
        return {
            "status": "error", "error": "INVALID_UNITY_COMMAND",
            "usage": ["/unity list", "/unity preview shooter_vertical"],
        }
