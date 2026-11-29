"""Local, evidence-based explanations for the VS Code card API."""
from __future__ import annotations

import ast
import io
from pathlib import PureWindowsPath
import re
from textwrap import dedent
import tokenize
from typing import Any


_MAX_ANALYZED_CHARACTERS = 60_000
_MAX_ANALYZED_LINE = 1_000
_LANGUAGE_ALIASES = {
    "python": "python", "py": "python", "cpp": "cpp", "c++": "cpp", "cc": "cpp",
    "cxx": "cpp", "hpp": "cpp", "vc++": "cpp", "msvc": "cpp", "h": "cpp",
    "c": "c", "typescriptreact": "typescriptreact", "tsx": "typescriptreact",
    "typescript": "typescript", "ts": "typescript", "javascriptreact": "javascriptreact",
    "jsx": "javascriptreact", "javascript": "javascript", "js": "javascript",
    "go": "go", "golang": "go",
}


def normalize_language(language: str, filename: str = "") -> str:
    lang = language.strip().lower()
    if lang in _LANGUAGE_ALIASES:
        return _LANGUAGE_ALIASES[lang]
    if lang not in ("", "plaintext"):
        return lang
    suffix = PureWindowsPath(filename).suffix.lower().lstrip(".")
    return _LANGUAGE_ALIASES.get(suffix, "plaintext")


# 言語別の構文・キーワード解説ルール: (正規表現, トークン表示名, ラベル, 詳しい意味)
SYNTAX_RULES: dict[str, list[tuple[str, str, str, str]]] = {
    "python": [
        (r"\basync\s+def\b", "async def", "非同期関数", "通信やファイル待ちの間に他の処理を止めず並行実行できる関数です。呼び出し側では await を付けます。"),
        (r"\bawait\b", "await", "非同期待機", "待てるオブジェクトの結果を受け取ります。待機中は他のタスクに実行を譲れます。"),
        (r"@\w+", "@デコレータ", "デコレータ", "直後の関数やクラスに追加機能（ルーティング、キャッシュ、プロパティ化など）を被せる仕組みです。"),
        (r"\bwith\s+", "with 文", "コンテキスト管理", "ファイルやロックなどをブロック終了時に自動で安全に閉じる構文です。"),
        (r"\btry\s*:", "try / except", "例外処理", "エラーが起きそうな処理を囲み、失敗時にプログラム全体が落ちないよう受け止めます。"),
        (r"\bdataclass\b", "@dataclass", "データクラス", "データを保持するクラスで __init__ や表示用メソッドを自動生成してくれます。"),
        (r"\[.+\s+for\s+.+\s+in\s+.+\]", "リスト内包表記", "内包表記", "ループとリスト作成を1行で簡潔に書く Python 特有の書き方です。"),
        (r"->\s*[\w\[\], |]+:", "-> 型ヒント", "戻り値の型注釈", "この関数がどの型の値を返すかを明示しています（実行を強制はしませんがバグ防止に役立ちます）。"),
    ],
    "cpp": [
        (r"#include\s*[<\"][^>\"]+[>\"]", "#include", "ヘッダ取り込み", "標準ライブラリや別ファイルで定義された機能（型・関数・定数）をこのファイルへ読み込みます。"),
        (r"\bstd::(?:unique_ptr|shared_ptr|weak_ptr)\b", "スマートポインタ", "自動メモリ管理", "unique_ptr は所有権を単独で持ち、shared_ptr は共有します。weak_ptr は所有せず、shared_ptr が管理する対象を参照します。"),
        (r"\bstd::(?:vector|map|unordered_map|string)\b", "STLコンテナ", "標準データ構造", "動的配列（vector）や連想配列（map）など、C++標準ライブラリが提供する安全なデータ構造です。"),
        (r"\b(?:nullptr|NULL)\b", "nullptr", "ヌルポインタ", "「どこも指していないポインタ」を表します。VC++ では NULL より型安全な nullptr が推奨されます。"),
        (r"(?:->)", "-> 演算子", "ポインタ経由アクセス", "ポインタが指している先のオブジェクトのメンバー（関数や変数）にアクセスします。"),
        (r"\bconst\b", "const", "不変指定", "値やオブジェクトが書き換えられないことをコンパイラに保証させます。バグ防止と最適化に効きます。"),
        (r"\b(?:HWND|HRESULT|DWORD|LPCWSTR|WINAPI|LRESULT|WPARAM|LPARAM)\b", "Win32 API型", "Windows固有型", "VC++ / Windows開発で使われるウィンドウハンドルや戻り値コードなどの型です。"),
        (r"\b(?:template\s*<|typename\b)", "template", "テンプレート", "型をパラメータにして、int でも string でも使い回せる汎用コードを作る仕組みです。"),
        (r"&[A-Za-z_]\w*|\w+\s*&", "&（参照 / アドレス）", "参照・アドレス取得", "変数をコピーせず元の実体を直接扱う「参照」、またはメモリアドレスの取得を意味します。"),
    ],
    "c": [
        (r"#include\s*[<\"][^>\"]+[>\"]", "#include", "ヘッダ取り込み", "標準入出力（stdio.h）や別ファイルの関数宣言を読み込みます。"),
        (r"\bmalloc\b|\bcalloc\b|\bfree\b", "malloc / free", "動的メモリ確保・解放", "ヒープ領域にメモリを確保・解放します。確保したら必ず free しないとメモリリークになります。"),
        (r"\bstruct\b", "struct", "構造体", "関連する複数の変数を1つのデータ型にまとめる仕組みです。"),
        (r"->", "-> 演算子", "ポインタ経由アクセス", "構造体ポインタが指す先のメンバーにアクセスします。"),
        (r"\bprintf\b|\bsprintf\b|\bsnprintf\b", "printf系", "書式付き出力", "%d（整数）や %s（文字列）などの書式指定子を使って文字列を整形・出力します。"),
    ],
    "typescriptreact": [
        (r"\buseState\s*(?:<[^>]+>)?\(", "useState", "React状態管理", "画面に表示される状態（値）を保持し、更新関数を呼ぶとコンポーネントが自動で再描画されます。"),
        (r"\buseEffect\s*\(", "useEffect", "副作用フック", "画面表示後や依存配列の値が変わったタイミングで、API通信・タイマー・イベント登録などを実行します。"),
        (r"\buseMemo\b|\buseCallback\b", "useMemo / useCallback", "再計算の最適化", "不要な再計算や関数再生成を防ぎ、画面描画のパフォーマンスを保つフックです。"),
        (r"\binterface\s+\w+|\btype\s+\w+\s*=", "interface / type", "TypeScript型定義", "コンポーネントが受け取る Props やデータ構造の形を事前に定義し、タイプミスを検出します。"),
        (r"\bexport\s+(?:default\s+)?(?:const|function)\b", "export", "外部公開", "このコンポーネントや関数を他のファイルから import して使えるように公開します。"),
        (r"\bfetch\s*\(", "fetch", "非同期API通信", "バックエンドサーバー等へリクエストを送り、応答を待って画面へ反映する処理です。"),
        (r"className=", "className", "CSSクラス指定", "JSX/TSXでは HTML の class の代わりに className を使ってスタイル（Tailwind等）を当てます。"),
        (r"\{[^}]+\?\s*[^:]+:\s*[^}]+\}|\{[^}]+&&\s*<", "条件付きレンダリング", "画面の出し分け", "状態やフラグに応じて、JSX要素を表示するか切り替えています。"),
    ],
    "typescript": [
        (r"\binterface\s+\w+|\btype\s+\w+\s*=", "interface / type", "型定義", "オブジェクトや関数の入出力の型を明示し、コンパイル時にミスを防ぎます。"),
        (r"\basync\b|\bawait\b", "async / await", "非同期処理", "Promise の完了を同期処理のように読みやすく待機する構文です。"),
        (r"\bexport\b", "export", "モジュール公開", "他の TypeScript / JavaScript ファイルから参照できるようにします。"),
        (r"\?\.", "?. (オプショナルチェーン)", "安全なプロパティ参照", "左側が null / undefined でもエラーにせず undefined を返します。"),
        (r"\?\?", "?? (Null合体演算子)", "デフォルト値指定", "左側が null または undefined のときだけ右側の初期値を使います。"),
    ],
    "go": [
        (r"\bpackage\s+\w+", "package", "パッケージ宣言", "このファイルが属するGoパッケージ名です。実行可能プログラムの起点は package main になります。"),
        (r"if\s+err\s*!=\s*nil", "if err != nil", "Go流エラー処理", "Goでは例外を使わず、関数の戻り値 err を都度チェックして失敗時に早期リターンするのが基本です。"),
        (r"\bdefer\s+", "defer", "遅延実行", "この関数が終了する直前に必ず実行する後始末（ファイルのCloseやロック解除など）を予約します。"),
        (r"\bgo\s+\w+", "go (ゴルーチン)", "軽量並行処理", "別スレッド感覚で動く超軽量な並行タスク（ゴルーチン）を起動します。"),
        (r"\bchan\b|<-", "chan / <-", "チャネル通信", "ゴルーチン同士で安全にデータをやり取りするためのパイプ（チャネル）です。"),
        (r"\btype\s+\w+\s+struct\b", "struct", "構造体", "Goにはclassの代わりにstructがあり、メソッドを紐づけてオブジェクトのように扱います。"),
        (r"\btype\s+\w+\s+interface\b", "interface", "インターフェース", "「このメソッドを持っていればOK」という振る舞いの契約を定義します（明示的なimplementsは不要）。"),
        (r":=", ":= (短縮変数宣言)", "型推論付き宣言", "右辺の値から型を自動推論して新しい変数を宣言・初期化します。"),
        (r"func\s*\([^)]+\)\s*\w+", "メソッドレシーバ", "構造体メソッド", "構造体に紐づくメソッドです。(*Type) のように * が付くと元の構造体を直接書き換えられます。"),
    ],
}

# 言語ごとの注意点ルール
WATCHOUT_RULES: dict[str, list[tuple[str, str]]] = {
    "python": [
        (r"except\s*:", "`except:` のみだと KeyboardInterrupt 等まで握りつぶすため、`except Exception as e:` と書くと安全です。"),
        (r"def\s+\w+\([^)]*=\s*(?:\[\]|\{\})", "関数のデフォルト引数に `[]` や `{}` を使うと呼び出し間で共有されてバグになりやすいです（`None` 推奨）。"),
        (r"\bopen\(", "`with open(...) as f:` を使うと例外発生時も確実にファイルが閉じられます。"),
    ],
    "cpp": [
        (r"\bnew\b", "生の `new` を使う場合は対応する `delete` 漏れに注意してください。可能なら `std::make_unique` 等のスマートポインタが安全です。"),
        (r"\bstrcpy\b|\bsprintf\b|\bgets\b", "バッファオーバーフローの危険がある古いC関数です。VC++ では `snprintf` や `std::string` の利用が推奨されます。"),
        (r"==\s*NULL|\bNULL\b", "C++11以降・VC++では整数 0 との混同を避けるため `nullptr` を使うのが安全です。"),
    ],
    "c": [
        (r"\bmalloc\b|\bcalloc\b", "確保したメモリが `NULL` でないかのチェックと、使用後の `free()` 忘れに注意してください。"),
        (r"\bstrcpy\b|\bsprintf\b", "出力先の容量と文字列の終端を確認します。書式付き出力では `snprintf` の戻り値で切り詰めを検出できます。"),
    ],
    "typescriptreact": [
        (r"\buseEffect\s*\([^)]*\)\s*;?$", "`useEffect` の第2引数（依存配列）を省略すると毎レンダーごとに再実行され、無限ループの原因になりやすいです。"),
        (r"\bany\b", "`any` 型が多用されると TypeScript の型チェックが効かなくなります。`unknown` や具体的な `interface` を検討してください。"),
        (r"dangerouslySetInnerHTML", "XSSリスクがあるため、埋め込むHTMLは必ずエスケープ・サニタイズしてください。"),
    ],
    "go": [
        (r"\bdefer\b.*\bfor\b|\bfor\b[\s\S]{0,120}\bdefer\b", "ループ内で `defer` を使うと関数終了までリソース解放されません。ループ本体を別関数に切り出すと安全です。"),
        (r"_\s*=\s*\w+\(", "戻り値（特に `err`）を `_` で捨てている箇所は、失敗時に気づきにくくなるため注意してください。"),
    ],
}


def _extract_python_structure(code: str, tree: ast.Module | None) -> dict[str, Any]:
    info: dict[str, Any] = {
        "imports": [],
        "classes": [],
        "functions": [],
    }
    if tree is None:
        # 選択範囲が途中からの断片コードの場合は正規表現で拾う
        info["classes"] = re.findall(r"^\s*class\s+([A-Za-z_]\w*)", code, re.MULTILINE)
        info["functions"] = re.findall(r"^\s*(?:async\s+)?def\s+([A-Za-z_]\w*)", code, re.MULTILINE)
        info["imports"] = re.findall(r"^\s*(?:from\s+([\w.]+)\s+import|import\s+([\w.]+))", code, re.MULTILINE)
        info["imports"] = [a or b for a, b in info["imports"]]
        return info

    for node in tree.body:
        if isinstance(node, ast.Import):
            info["imports"].extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            info["imports"].append(node.module)
        elif isinstance(node, ast.ClassDef):
            methods = [n.name for n in node.body if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
            info["classes"].append({"name": node.name, "methods": methods[:6]})
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            args = [a.arg for a in node.args.args]
            prefix = "async " if isinstance(node, ast.AsyncFunctionDef) else ""
            info["functions"].append(f"{prefix}{node.name}({', '.join(args[:4])})")
    return info


def _extract_generic_symbols(code: str, lang: str) -> dict[str, list[str]]:
    classes: list[str] = []
    functions: list[str] = []
    imports: list[str] = []

    if lang in {"cpp", "c"}:
        imports = re.findall(r'#include\s*[<"]([^>"]+)[>"]', code)
        classes = re.findall(r"\b(?:class|struct)\s+([A-Za-z_]\w*)", code)
        signatures = re.findall(
            r"(?m)^[ \t]*([\w:~<>&*][\w:~<>&* \t]*)\([^;{}\n]*\)[ \t]*(?:const[ \t]*)?\{",
            code,
        )
        for signature in signatures:
            parts = signature.split()
            if len(parts) > 1 and parts[-1] not in {"if", "for", "while", "switch", "catch"}:
                functions.append(parts[-1].lstrip("*&"))
    elif lang in {"typescriptreact", "typescript", "javascriptreact", "javascript"}:
        imports = re.findall(r'from\s+[\'"]([^\'"]+)[\'"]', code)
        classes = re.findall(r"\b(?:interface|type|class)\s+([A-Za-z_]\w*)", code)
        fn1 = re.findall(r"\b(?:export\s+)?(?:async\s+)?function\s+([A-Za-z_]\w*)", code)
        fn2 = re.findall(r"\b(?:export\s+)?const\s+([A-Za-z_]\w*)\s*(?::[^=]+)?=\s*(?:async\s*)?\(", code)
        functions = list(dict.fromkeys([*fn1, *fn2]))
    elif lang == "go":
        imports = re.findall(r'"([^"]+)"', "\n".join(re.findall(r'import\s+(?:\([\s\S]*?\)|"[^"]+")', code)))
        classes = re.findall(r"\btype\s+([A-Za-z_]\w*)\s+(?:struct|interface)\b", code)
        functions = re.findall(r"\bfunc\s+(?:\([^)]+\)\s*)?([A-Za-z_]\w*)\s*\(", code)
    else:
        functions = re.findall(r"\b(?:def|function|func|class)\s+([A-Za-z_]\w*)", code)

    return {
        "imports": list(dict.fromkeys(imports))[:8],
        "classes": list(dict.fromkeys(classes))[:8],
        "functions": list(dict.fromkeys(functions))[:10],
    }


def _collect_syntax_notes(code: str, lang: str) -> list[dict[str, str]]:
    rule_key = "typescriptreact" if lang in {"typescriptreact", "javascriptreact"} else (
        "typescript" if lang in {"typescript", "javascript"} else lang
    )
    rules = SYNTAX_RULES.get(rule_key, [])
    notes: list[dict[str, str]] = []
    seen: set[str] = set()
    for pattern, token, label, meaning in rules:
        if token in seen:
            continue
        if re.search(pattern, code, re.MULTILINE):
            seen.add(token)
            notes.append({"token": token, "label": label, "meaning": meaning})
    return notes[:8]


def _collect_watchouts(code: str, lang: str) -> list[str]:
    rule_key = "typescriptreact" if lang in {"typescriptreact", "javascriptreact"} else lang
    rules = WATCHOUT_RULES.get(rule_key, [])
    found: list[str] = []
    for pattern, advice in rules:
        if re.search(pattern, code, re.MULTILINE):
            found.append(advice)
    return found[:4]


def _infer_role_phrase(code: str, lang: str, symbols: dict[str, Any]) -> str:
    lower = code.lower()
    if lang in {"typescriptreact", "javascriptreact"} and ("return (" in code or "<div" in lower or "<button" in lower):
        return "画面のUIコンポーネントを描画し、ユーザー操作や状態を管理する処理"
    if lang == "cpp" and any(w in code for w in ("HWND", "WinMain", "WndProc", "MessageBox")):
        return "Windows API を使ってウィンドウやシステムイベントを扱う VC++ 処理"
    if lang in {"cpp", "c"} and "int main" in code:
        return "プログラムの起点（main関数）から順次処理を実行するコード"
    if lang == "go" and ("http.Handle" in code or "http.ListenAndServe" in code or "gin." in code):
        return "HTTPサーバーやAPIエンドポイントを処理する Go コード"
    if "fastapi" in lower or "@router." in lower or "@app." in lower:
        return "Web API のリクエストを受け取り、処理結果を返すバックエンド処理"
    if "fetch(" in lower or "requests." in lower or "urllib" in lower:
        return "外部またはローカルのAPIと通信してデータをやり取りする処理"
    if "json.load" in lower or "json.parse" in lower or "json.unmarshal" in lower:
        return "JSONデータを読み込んで構造化・変換する処理"
    if symbols.get("classes"):
        return "データ構造や機能単位（クラス／構造体／型）を定義するコード"
    if symbols.get("functions"):
        return "特定の処理を関数としてまとめたロジック"
    return "処理の一部を切り出したコードブロック"


_JS_COMMENTS = re.compile(r'''("(?:\\.|[^"\\])*"|'(?:\\.|[^'\\])*'|`(?:\\.|[^`\\])*`)|//[^\r\n]*|/\*[\s\S]*?(?:\*/|\Z)''')
_FETCH = re.compile(r"""(?<![\w.$])fetch\s*\(\s*(?:(['"])([^'"\r\n]{1,200})\1|([a-zA-Z_$][\w.$]*))""")
_HTTP_METHODS = {'get', 'post', 'put', 'patch', 'delete', 'head', 'options'}


def _source_views(code: str, language: str) -> tuple[str, str]:
    """Return source without comments and a syntax-only view without strings."""
    def mask(value: str) -> str:
        return re.sub(r"[^\r\n]", " ", value)

    if language != "python":
        source = _JS_COMMENTS.sub(lambda match: match[0] if match[1] else mask(match[0]), code)
        return source, _JS_COMMENTS.sub(lambda match: mask(match[0]), source)

    source_lines = code.split("\n")
    syntax_lines = source_lines.copy()
    try:
        for token in tokenize.generate_tokens(io.StringIO(code).readline):
            if token.type not in (tokenize.COMMENT, tokenize.STRING):
                continue
            start_row, start_col = token.start
            end_row, end_col = token.end
            for row in range(start_row, end_row + 1):
                line = syntax_lines[row - 1]
                start = start_col if row == start_row else 0
                end = end_col if row == end_row else len(line)
                syntax_lines[row - 1] = line[:start] + mask(line[start:end]) + line[end:]
            if token.type == tokenize.COMMENT:
                line = source_lines[start_row - 1]
                source_lines[start_row - 1] = line[:start_col] + mask(line[start_col:])
    except (IndentationError, tokenize.TokenError, SyntaxError):
        pass
    return "\n".join(source_lines), "\n".join(syntax_lines)


def _format_line_ref(offset_line: int, start_line: int | None = None) -> str:
    if isinstance(start_line, int) and start_line >= 1:
        return f"L{start_line + offset_line - 1}"
    return f"入力内L{offset_line}"


def _python_flow(tree: ast.Module | None, start_line: int | None = None) -> list[str]:
    if tree is None:
        return []
    flow: list[str] = []
    prefixes: dict[str, str] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call):
            if _call_name(node.value) == 'APIRouter':
                for target in node.targets:
                    if isinstance(target, ast.Name):
                        prefix = next((keyword.value.value for keyword in node.value.keywords
                                       if keyword.arg == 'prefix' and isinstance(keyword.value, ast.Constant)
                                       and isinstance(keyword.value.value, str)), '')
                        prefixes[target.id] = prefix[:200]

    for function in tree.body:
        if not isinstance(function, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for decorator in function.decorator_list:
            if not isinstance(decorator, ast.Call) or not isinstance(decorator.func, ast.Attribute):
                continue
            receiver = decorator.func.value
            method = decorator.func.attr
            if not isinstance(receiver, ast.Name) or method not in _HTTP_METHODS:
                continue
            if receiver.id not in prefixes and receiver.id not in ('router', 'app'):
                continue
            if not decorator.args or not isinstance(decorator.args[0], ast.Constant):
                continue
            path = decorator.args[0].value
            if not isinstance(path, str) or len(path) > 200 or not path.startswith('/'):
                continue
            route = prefixes.get(receiver.id, '') + path
            flow.append(f"{_format_line_ref(decorator.lineno, start_line)}: {method.upper()} `{route}` を受けるルートとして `{function.name}` を定義しています。")
            nodes = list(_function_body_nodes(function))
            for node in nodes:
                if isinstance(node, ast.Call) and _call_name(node) == 'add_task':
                    flow.append(f"{_format_line_ref(node.lineno, start_line)}: `add_task()` で処理を登録しています。FastAPIの `BackgroundTasks` なら、レスポンス送信後にその処理が実行されます。")
                    break
            for node in nodes:
                if isinstance(node, ast.Return):
                    flow.append(_describe_return(node, start_line))
            if len(flow) >= 6:
                return flow[:6]
    return flow


def _call_name(node: ast.Call) -> str:
    if isinstance(node.func, ast.Name):
        return node.func.id
    if isinstance(node.func, ast.Attribute):
        return node.func.attr
    return ''


def _function_body_nodes(function: ast.FunctionDef | ast.AsyncFunctionDef):
    stack = list(reversed(function.body))
    while stack:
        node = stack.pop()
        yield node
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
            stack.extend(reversed(list(ast.iter_child_nodes(node))))


def _describe_return(node: ast.Return, start_line: int | None = None) -> str:
    lead = f"{_format_line_ref(node.lineno, start_line)}: `return` で"
    value = node.value
    if isinstance(value, ast.Dict):
        return lead + "辞書を返します。FastAPIでは通常JSONに変換されます。"
    if isinstance(value, ast.Call) and _call_name(value) in ('Response', 'JSONResponse'):
        media_type = next((item.value.value for item in value.keywords
                           if item.arg == 'media_type' and isinstance(item.value, ast.Constant)
                           and isinstance(item.value.value, str)), '')
        if media_type:
            return lead + f"`{media_type[:80]}` のレスポンスを返します。"
        return lead + f"`{_call_name(value)}` を返します。"
    return lead + "この分岐の処理結果を返します。"


def _frontend_flow(source: str, syntax: str, start_line: int | None = None) -> list[str]:
    flow: list[str] = []
    for number, (line, signals) in enumerate(zip(source.split("\n"), syntax.split("\n")), 1):
        ref = _format_line_ref(number, start_line)
        if match := re.search(r"\bon(?:Click|Submit)\s*=\s*\{\s*([a-zA-Z_$][\w.$]*)\s*\}", signals):
            flow.append(f"{ref}: 画面の操作に `{match[1]}` を結び付けています。")
        if (match := _FETCH.search(line)) and signals[match.start():].startswith("fetch"):
            target = match[2] or match[3]
            flow.append(f"{ref}: `fetch()` が `{target}` にHTTPリクエストを送ります。")
        if match := re.search(r"\b([a-zA-Z_$][\w$]*)\.(json|blob)\s*\(", signals):
            conversion = "JSONを読み取ります" if match[2] == 'json' else "本体をBlobとして読み取ります"
            flow.append(f"{ref}: `{match[1]}.{match[2]}()` が呼ばれ、{conversion}。")
        if len(flow) >= 6:
            break
    return flow[:6]


def _go_flow(source: str, syntax: str, start_line: int | None = None) -> list[str]:
    """GoコードのHTTPルート・defer・エラー分岐・ゴルーチン起動を追う。"""
    flow: list[str] = []
    for number, (line, signals) in enumerate(zip(source.split("\n"), syntax.split("\n")), 1):
        ref = _format_line_ref(number, start_line)
        if match := re.search(r'\b(?:http|mux)\.(HandleFunc|Handle)\s*\(\s*"([^"]+)"\s*,\s*([A-Za-z_]\w*)', line):
            if re.search(r"\b(?:http|mux)\.(?:HandleFunc|Handle)\s*\(", signals):
                flow.append(f"{ref}: `{match[2]}` へのHTTPリクエストを `{match[3]}` に紐付けています。")
        elif match := re.search(r'\b\w+\.(GET|POST|PUT|DELETE|PATCH)\s*\(\s*"([^"]+)"', line):
            if re.search(r"\.\b(?:GET|POST|PUT|DELETE|PATCH)\s*\(", signals):
                flow.append(f"{ref}: {match[1]} `{match[2]}` のルートハンドラを登録しています。")
        if match := re.search(r"\bdefer\s+([A-Za-z_][\w.]*\s*\()", signals):
            flow.append(f"{ref}: `defer {match[1]}...)` で関数終了時の後始末を予約しています。")
        if re.search(r"\bif\s+err\s*!=\s*nil\b", signals):
            flow.append(f"{ref}: `err != nil` を判定し、エラー発生時の分岐へ進みます。")
        if match := re.search(r"\bgo\s+(func\b|[A-Za-z_][\w.]*\s*\()", signals):
            target = "無名関数" if match[1] == "func" else f"`{match[1]}...)`"
            flow.append(f"{ref}: ゴルーチンで {target} を並行起動しています。")
        if match := re.search(r"\bjson\.(NewEncoder|NewDecoder|Marshal|Unmarshal)\s*\(", signals):
            flow.append(f"{ref}: `json.{match[1]}()` でJSONの変換・入出力を行っています。")
        if len(flow) >= 6:
            break
    return flow[:6]


def _cpp_flow(source: str, syntax: str, start_line: int | None = None) -> list[str]:
    """VC++ / C++ / C コードのWin32メッセージ分岐・メモリ確保・主要API呼び出しを追う。"""
    flow: list[str] = []
    for number, (line, signals) in enumerate(zip(source.split("\n"), syntax.split("\n")), 1):
        ref = _format_line_ref(number, start_line)
        if match := re.search(r"\bcase\s+(WM_[A-Z0-9_]+)\s*:", signals):
            flow.append(f"{ref}: Windowsメッセージ `{match[1]}` を受け取ったときの分岐を処理しています。")
        if match := re.search(r"\b(CreateWindowEx[AW]?|CreateWindow[AW]?|MessageBox[AW]?|PostQuitMessage|DefWindowProc[AW]?)\s*\(", signals):
            flow.append(f"{ref}: Win32 API `{match[1]}()` を呼び出しています。")
        if match := re.search(r"\bstd::(make_unique|make_shared)\s*<([^>]+)>", signals):
            flow.append(f"{ref}: `std::{match[1]}<{match[2].strip()}>` でスマートポインタ管理のオブジェクトを生成しています。")
        elif match := re.search(r"\b(malloc|calloc|free)\s*\(", signals):
            action = "動的メモリを確保" if match[1] != "free" else "確保済みメモリを解放"
            flow.append(f"{ref}: `{match[1]}()` で{action}しています。")
        if re.search(r"\breturn\b", signals) and len(flow) < 6:
            if re.search(r"\breturn\s+0\s*;", signals):
                flow.append(f"{ref}: `return 0;` で正常終了（または処理完了）を返しています。")
        if len(flow) >= 6:
            break
    return flow[:6]


_DIAGNOSTIC_ADVICE_RULES: list[tuple[str, str]] = [
    (
        r"is not defined|not defined|\bundefined\b|undeclared identifier",
        "未定義の変数・関数を参照しています。スペルミス、スコープ外参照、または import / #include 漏れを確認してください。",
    ),
    (
        r"ModuleNotFoundError|No module named|Cannot find module|cannot find package",
        "モジュールやパッケージが見つかりません。相対パスの階層、パッケージのインストール状態、または PYTHONPATH / tsconfig のパス設定を確認してください。",
    ),
    (
        r"does not exist on type|has no attribute|no field or method",
        "存在しないプロパティやメソッドにアクセスしています。型定義（interface / struct / class）や null/undefined チェックの有無を確認してください。",
    ),
    (
        r"declared and not used|is declared but its value is never read|unused variable",
        "宣言されたが使われていない変数があります。不要なら削除するか、Go の場合は `_` で明示的に破棄してください。",
    ),
    (
        r"SyntaxError|expected ['\";)]|unexpected token|syntax error",
        "構文エラーが発生しています。直前の行のカッコ・クォート・セミコロンの閉じ忘れやインデントを確認してください。",
    ),
    (
        r"TypeError|cannot use .+ as|incompatible types|is not assignable to type",
        "型の不一致が起きています。関数の引数型・戻り値型と実際に渡している値の型を照合してください。",
    ),
]


def _diagnose_advice(diagnostics: list[dict[str, Any]]) -> list[str]:
    advice: list[str] = []
    seen: set[str] = set()
    for diag in diagnostics[:8]:
        msg = str(diag.get("message", "") or "")
        line = diag.get("line", 1)
        for pattern, hint in _DIAGNOSTIC_ADVICE_RULES:
            if hint not in seen and re.search(pattern, msg, re.IGNORECASE):
                seen.add(hint)
                advice.append(f"L{line} の診断に対するヒント: {hint}")
                break
    return advice[:4]


def build_multilang_explanation(
    *,
    code: str,
    language: str,
    filename: str,
    diagnostics: list[dict[str, Any]] | None = None,
    knowledge_hints: list[str] | None = None,
    start_line: int | None = None,
) -> dict[str, Any]:
    """
    Python / VC++ (C/C++) / TSX (TS/JS) / Go に対応し、
    「大体こういう意味（rough_meaning）」と「詳しい説明（detailed_explanation）」の
    2段階で日本語解説を生成する。既存カード表示用の fields も完全互換で返す。
    """
    norm_lang = normalize_language(language, filename)
    diagnostics = diagnostics or []
    knowledge_hints = knowledge_hints or []

    bounded_code = code[:_MAX_ANALYZED_CHARACTERS]
    lines = bounded_code.splitlines()
    truncated = len(code) > len(bounded_code) or any(len(line) > _MAX_ANALYZED_LINE for line in lines)
    if truncated:
        if len(code) > len(bounded_code) and not bounded_code.endswith(("\n", "\r")):
            lines.pop()
        lines = [line[:_MAX_ANALYZED_LINE] for line in lines]
        bounded_code = "\n".join(lines)
    source, syntax = _source_views(bounded_code, norm_lang)

    tree = None
    if norm_lang == "python":
        try:
            tree = ast.parse(dedent(bounded_code))
        except (SyntaxError, ValueError, RecursionError):
            pass
        py_info = _extract_python_structure(source, tree)
        class_names = [
            c["name"] if isinstance(c, dict) else str(c)
            for c in py_info["classes"]
        ]
        symbols = {
            "imports": py_info["imports"][:8],
            "classes": class_names[:8],
            "functions": py_info["functions"][:10],
            "raw_classes": py_info["classes"],
        }
    else:
        symbols = _extract_generic_symbols(source, norm_lang)

    if norm_lang == "python":
        observed_flow = _python_flow(tree, start_line=start_line)
    elif norm_lang in {"typescriptreact", "typescript", "javascriptreact", "javascript"}:
        observed_flow = _frontend_flow(source, syntax, start_line=start_line)
    elif norm_lang == "go":
        observed_flow = _go_flow(source, syntax, start_line=start_line)
    elif norm_lang in {"cpp", "c"}:
        observed_flow = _cpp_flow(source, syntax, start_line=start_line)
    else:
        observed_flow = []

    role_phrase = _infer_role_phrase(syntax, norm_lang, symbols)
    syntax_source = source if norm_lang in {"c", "cpp"} else syntax
    syntax_notes = _collect_syntax_notes(syntax_source, norm_lang)
    diagnostic_advice = _diagnose_advice(diagnostics)
    watchouts = [*diagnostic_advice, *_collect_watchouts(syntax, norm_lang)][:6]

    lang_display_map = {
        "python": "Python",
        "cpp": "VC++ / C++",
        "c": "C言語",
        "typescriptreact": "TSX (React + TypeScript)",
        "typescript": "TypeScript",
        "javascriptreact": "JSX (React)",
        "javascript": "JavaScript",
        "go": "Go",
    }
    lang_label = lang_display_map.get(norm_lang, norm_lang)

    # 1. 「大体こういう意味」（ざっくり要約）
    rough_parts = [f"これは {lang_label} で書かれた「{role_phrase}」です。"]
    if symbols["classes"]:
        rough_parts.append(f"主な型・クラス: {', '.join(symbols['classes'][:4])}")
    if symbols["functions"]:
        rough_parts.append(f"主な関数・処理: {', '.join(symbols['functions'][:4])}")
    if diagnostics:
        rough_parts.append(
            f"VS Codeから診断が {len(diagnostics)} 件届いています。"
        )
    if truncated:
        rough_parts.append("入力が長いため、解析範囲を制限しています。")
    rough_meaning = " ".join(rough_parts)

    # 2. 「詳しい説明」（ステップ・構文・注意点）
    range_note = (
        f"L{start_line}〜L{start_line + max(0, len(lines) - 1)}"
        if isinstance(start_line, int) and start_line >= 1
        else f"解析対象{len(lines)}行"
    )
    flow_steps: list[str] = [
        f"`{filename}` から届いた範囲（{lang_label}・{range_note}）を読み取りました。"
    ]
    flow_steps.extend(observed_flow)
    if truncated:
        flow_steps.append("長い入力は先頭60,000文字、各行は先頭1,000文字までを解析対象にしています。")
    if symbols["imports"]:
        flow_steps.append(
            f"外部・標準の依存取り込み: {', '.join(symbols['imports'][:6])} を利用しています。"
        )
    if norm_lang == "python" and symbols.get("raw_classes"):
        for cls in symbols["raw_classes"][:3]:
            if isinstance(cls, dict) and cls.get("methods"):
                flow_steps.append(
                    f"クラス `{cls['name']}` はメソッド（{', '.join(cls['methods'])}）を持っています。"
                )
            elif isinstance(cls, dict):
                flow_steps.append(f"クラス `{cls['name']}` を定義しています。")
    elif symbols["classes"]:
        flow_steps.append(f"型・構造体・クラス定義: {', '.join(symbols['classes'][:5])}")

    if symbols["functions"]:
        flow_steps.append(f"定義されている主な関数・コンポーネント: {', '.join(symbols['functions'][:6])}")

    if diagnostics:
        diag_lines = [
            f"L{d.get('line', 1)} [{str(d.get('severity', 'error')).upper()}] {d.get('message', '')}"
            for d in diagnostics[:5]
        ]
        flow_steps.append("VS Codeから受け取ったファイル行番号と診断:\n" + "\n".join(diag_lines))

    if knowledge_hints:
        flow_steps.append("関連するローカル知識: " + " / ".join(knowledge_hints[:3]))

    tips = (
        watchouts[0]
        if watchouts
        else (
            "エラー文脈が付与されているため、まずは先頭の行番号と型・インポート整合性を確認してください。"
            if diagnostics
            else "気になる関数や処理ブロックだけを選択して実行すると、さらに焦点が絞られた解説になります。"
        )
    )

    hashtags = [f"#{norm_lang}", "#ToAI", "#VSCode"]
    if diagnostics:
        hashtags.append("#デバッグ")

    return {
        # 既存UI・SNSカードとの完全互換フィールド
        "title": f"{filename} の日本語解説（{lang_label}）",
        "engine": "to-model-local",
        "engine_version": "v54",
        "tldr": rough_meaning,
        "steps": flow_steps,
        "tips": tips,
        "hashtags": hashtags,
        # 新規：2段階解説専用フィールド
        "language_label": lang_label,
        "rough_meaning": rough_meaning,
        "detailed_explanation": {
            "overview": f"`{filename}` 内の {lang_label} コードについて、構造・使われている構文・注意点を整理しました。",
            "flow_steps": flow_steps,
            "syntax_notes": syntax_notes,
            "watchouts": watchouts,
            "diagnostic_advice": diagnostic_advice,
        },
    }
