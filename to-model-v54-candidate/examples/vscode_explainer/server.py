"""Local explanation bridge for the existing To VS Code extension (V54)."""
from typing import Any

from fastapi import FastAPI
from pydantic import BaseModel, Field

from to_model.retrieval import Entry, LocalIndex
from to_model.vscode_explainer import build_multilang_explanation

app = FastAPI()

DEFAULT_INDEX = LocalIndex([
    Entry(
        key="fastapi router response",
        text="FastAPIでは APIRouter(prefix=...) でパスをまとめ、辞書を返すとJSON、Response(media_type=...) でバイナリや音声を返せます。",
        source="builtin:fastapi",
        domain="vscode",
    ),
    Entry(
        key="react tsx fetch useState useEffect",
        text="TSXでは useState で画面状態を保持し、イベントハンドラ内の fetch() でローカルAPIを呼び出して結果を反映します。",
        source="builtin:tsx",
        domain="vscode",
    ),
    Entry(
        key="cpp win32 wndproc hwnd unique_ptr",
        text="VC++ / Win32では WndProc の switch(msg) で WM_PAINT や WM_DESTROY を分岐処理し、動的メモリは std::unique_ptr で管理すると安全です。",
        source="builtin:cpp",
        domain="vscode",
    ),
    Entry(
        key="go http defer err goroutine",
        text="Goでは if err != nil で早期リターンし、defer でリソース解放を予約します。http.HandleFunc でルートを登録できます。",
        source="builtin:go",
        domain="vscode",
    ),
])


class DiagnosticItem(BaseModel):
    severity: str = Field(default='error', max_length=40)
    line: int = Field(default=1, ge=1)
    message: str = Field(default='', max_length=4000)


class ExplainCardRequest(BaseModel):
    code: str = Field(min_length=1)
    language: str = Field(default='plaintext', max_length=40)
    filename: str = Field(default='snippet.txt', max_length=500)
    diagnostics: list[DiagnosticItem] = Field(default_factory=list, max_length=50)
    start_line: int | None = Field(default=None, ge=1)


def _lookup_local_hints(request: ExplainCardRequest) -> list[str]:
    query = f"{request.language} {request.filename} {request.code[:160]}"[:240].strip()
    if not query:
        return []
    try:
        hits = DEFAULT_INDEX.search(query, domains=('vscode',), limit=2)
    except ValueError:
        return []
    return [hit.text for hit in hits]


@app.get('/api/vscode/health')
def health() -> dict[str, str]:
    return {'status': 'ok', 'service': 'to-model-vscode-explainer', 'version': 'v54'}


@app.post('/api/vscode/explain-card')
def explain_card(request: ExplainCardRequest) -> dict[str, Any]:
    diagnostics = [item.model_dump() for item in request.diagnostics]
    hints = _lookup_local_hints(request)
    explanation = build_multilang_explanation(
        code=request.code,
        language=request.language,
        filename=request.filename,
        diagnostics=diagnostics,
        knowledge_hints=hints,
        start_line=request.start_line,
    )
    return {
        'status': 'success',
        'filename': request.filename,
        'language': request.language,
        'code': request.code,
        'diagnostics_count': len(diagnostics),
        'knowledge_hints': hints,
        'explanation': explanation,
    }
