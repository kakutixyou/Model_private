"""Prepare human review of names, gameplay mechanisms and asset provenance."""
from __future__ import annotations

import json
import re
import unicodedata
from datetime import datetime, timezone
from difflib import SequenceMatcher
from html import escape
from pathlib import Path
from urllib.parse import quote_plus, urlsplit

JPLAT = "https://www.j-platpat.inpit.go.jp/"
TRADEMARK_GUIDE = "https://www.jpo.go.jp/support/startup/shohyo_search.html"
COPYRIGHT_GUIDE = "https://www.bunka.go.jp/seisaku/chosakuken/seidokaisetsu/chosakukensha_fumei/"
PATENT_GUIDE = "https://www.jpo.go.jp/news/shinchaku/event/seminer/text/document/2020_nyumon/1_2_1.pdf"


def normalize(value: str) -> str:
    value = unicodedata.normalize("NFKC", value).casefold()
    return "".join(chr(ord(char) + 0x60) if "ぁ" <= char <= "ゖ" else char
                   for char in value if char.isalnum() or char == "ー")


def match_names(query: str, text: str) -> str | None:
    if not query or not text:
        return None
    if query == text:
        return "表記・読みの正規化一致"
    if len(query) >= 3 and query in text:
        return "タイトル内に名称を含む"
    if len(query) >= 4 and abs(len(query) - len(text)) <= 2 and SequenceMatcher(None, query, text).ratio() >= 0.82:
        return "近い表記"
    return None


def source_link(url: object) -> str:
    if not isinstance(url, str):
        return ""
    try:
        parsed = urlsplit(url)
        if parsed.scheme in {"https", "http"} and parsed.hostname and not parsed.username and not parsed.password:
            return url
    except ValueError:
        pass
    return ""


def load_snapshots(directory: Path | None) -> tuple[list[dict], int]:
    if directory is None:
        return [], 0
    if not directory.is_dir():
        raise ValueError("Toの web_snapshots フォルダーを指定してください。")
    records = {}
    skipped = 0
    for path in sorted(directory.glob("snap_*.json")):
        try:
            if path.stat().st_size > 2_000_000:
                raise ValueError("large snapshot")
            data = json.loads(path.read_text(encoding="utf-8-sig"))
            if not isinstance(data, dict):
                raise ValueError("snapshot format")
            # Embedded assets and article bodies are not read into candidate rows.
            for page in [data, *(data.get("related_pages") or [])]:
                if not isinstance(page, dict):
                    continue
                url = source_link(page.get("source_url") or page.get("url"))
                title = page.get("page_title") or page.get("title")
                if url and isinstance(title, str) and title.strip():
                    date = page.get("captured_at") or data.get("captured_at")
                    records.setdefault(url, {"title": title.strip()[:300], "url": url,
                                             "captured_at": date[:35] if isinstance(date, str) else ""})
        except (OSError, ValueError, TypeError):
            skipped += 1
    return list(records.values()), skipped


def check_project(spec: dict, snapshot_directory: Path | None = None) -> dict:
    records, skipped = load_snapshots(snapshot_directory)
    indexed = [(normalize(item["title"]), item) for item in records]
    requests = [("ゲームタイトル", spec["title"], spec.get("title_reading", ""))]
    requests.extend(("キャラクター名", item["name"], item["reading"]) for item in spec["characters"])
    names = []
    rank = ["表記・読みの正規化一致", "タイトル内に名称を含む", "近い表記"]
    for category, name, reading in requests:
        keys = {normalize(value) for value in (name, reading)}
        keys.discard("")
        matches = []
        for title, item in indexed:
            kinds = [matched for key in keys if (matched := match_names(key, title))]
            if kinds:
                best = min(kinds, key=rank.index)
                matches.append({"reason": best, **item})
        matches.sort(key=lambda item: rank.index(item["reason"]))
        names.append({"category": category, "name": name, "reading": reading,
                      "search_url": "https://www.google.com/search?q=" + quote_plus(f'"{name}" ゲーム'),
                      "reading_search_url": ("https://www.google.com/search?q=" + quote_plus(f'"{reading}" ゲーム')
                                             if reading and reading != name else ""),
                      "snapshot_count": len(matches), "matches": matches[:25], "status": "要確認"})
    patents = [{"mechanic": mechanic, "search_url": "https://patents.google.com/?q=" + quote_plus(mechanic),
                "status": "請求項・権利状況未確認"} for mechanic in spec["mechanics"]]
    return {"title": spec["title"], "generated_at": datetime.now(timezone.utc).isoformat(),
            "snapshot_pages": len(records), "skipped_files": skipped, "names": names, "mechanics": patents,
            "assets": [{"asset": "サンプルキャラ、床、壁、マーカー", "origin": "Unityの基本形状から現プロジェクト内で生成"},
                       {"asset": "外部画像・モデル・音楽・フォント", "origin": "個別に追加する場合は素材の出典・ライセンス・利用条件を記録"}]}


def review_html(report: dict) -> str:
    def link(url: str, label: str) -> str:
        return f'<a href="{escape(url, quote=True)}">{escape(label)}</a>'

    parts = [
        "<!doctype html><html lang=ja><meta charset=utf-8>",
        '<meta name="viewport" content="width=device-width,initial-scale=1">',
        "<title>Unity 公開前の調査メモ</title>",
        "<style>body{font:16px/1.7 system-ui;margin:2rem auto;max-width:54rem;padding:0 1rem;"
        "color:#182331}li{margin:.35rem 0}section{border-top:1px solid #c8d0dc;margin-top:1rem}"
        "a{color:#004c9d}small{color:#525b68}</style>",
        f"<h1>{escape(report['title'])}｜公開前の調査メモ</h1>",
        f"<p>作成日時（UTC） {escape(report['generated_at'])} ／ 参照ページ {report['snapshot_pages']}件 ／ 読み込み除外 {report['skipped_files']}件</p>",
        "<section><h2>タイトル・キャラクター名</h2>",
        "<p>以下は保存ページのタイトルから抽出した候補です。候補0件でも登録・公開状況は未確認です。</p>",
        f"<p>{link(JPLAT, 'J-PlatPatで名称・読みと指定商品／役務を確認')} ／ {link(TRADEMARK_GUIDE, '特許庁の商標検索手順')}</p>",
    ]
    for item in report["names"]:
        reading = f"（{escape(item['reading'])}）" if item["reading"] else ""
        query = link(item["search_url"], "公開作品を検索")
        if item["reading_search_url"]:
            query += " ／ " + link(item["reading_search_url"], "読みで検索")
        parts.append(f"<h3>{escape(item['category'])}　{escape(item['name'])}{reading}</h3><p>{query} ／ 保存ページ候補 {item['snapshot_count']}件</p>")
        if item["matches"]:
            parts.append("<ul>")
            for hit in item["matches"]:
                parts.append(f"<li>{link(hit['url'], hit['title'])} <small>{escape(hit['reason'])} ／ "
                             f"{escape(hit['captured_at'] or '取得日なし')}</small></li>")
            parts.append("</ul>")
    parts.extend([
        "</section><section><h2>ゲームの仕組み・特許</h2>",
        f"<p>{link(JPLAT, 'J-PlatPatで番号・請求項・権利状況を確認')} ／ {link(PATENT_GUIDE, '特許庁の特許法解説')}</p>",
        "<p>候補が見つかったら、対象国・公報番号・確認日・権利状況・各請求項と実装の対応を記録してください。</p><ul>",
    ])
    parts.extend(f"<li>{escape(item['mechanic'])} ／ {link(item['search_url'], '関連する公報を検索')}</li>"
                 for item in report["mechanics"])
    if not report["mechanics"]:
        parts.append("<li>検索候補になる仕組みが入力されていません。</li>")
    parts.extend(["</ul></section><section><h2>素材の出典・ライセンス</h2><ul>"])
    parts.extend(f"<li>{escape(item['asset'])} ／ {escape(item['origin'])}</li>" for item in report["assets"])
    parts.append(f"</ul><p>{link(COPYRIGHT_GUIDE, '文化庁の著作物利用案内')}</p></section></html>")
    return "\n".join(parts)
