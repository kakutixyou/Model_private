"""Regression tests for the existing VS Code card contract."""
import importlib.util
import unittest

from to_model.vscode_explainer import build_multilang_explanation, normalize_language


def explain(code, language='python', filename='sample.py', **kwargs):
    return build_multilang_explanation(code=code, language=language, filename=filename, **kwargs)


class VSCodeExplainerTests(unittest.TestCase):
    def test_python_route_explains_request_and_response(self):
        result = explain(
            'from fastapi import APIRouter, Response\n'
            'router = APIRouter(prefix="/api/demo")\n'
            '@router.post("/play")\n'
            'def play(request):\n'
            '    return Response(content=data, media_type="audio/wav")\n',
            diagnostics=[{'line': 107, 'message': 'data is undefined', 'severity': 'warning'}],
            knowledge_hints=['ローカル教材'],
        )
        self.assertEqual(result['engine'], 'to-model-local')
        self.assertEqual(result['tldr'], result['rough_meaning'])
        self.assertEqual(result['steps'], result['detailed_explanation']['flow_steps'])
        steps = '\n'.join(result['steps'])
        self.assertIn('入力内L3: POST `/api/demo/play`', steps)
        self.assertIn('入力内L5: `return` で`audio/wav`', steps)
        self.assertIn('L107 [WARNING] data is undefined', steps)
        self.assertIn('ローカル教材', steps)

    def test_tsx_follows_event_fetch_and_blob(self):
        result = explain(
            'const response = await fetch("/api/demo/play", {method: "POST"});\n'
            'const wave = await response.blob();\n'
            'return <button onClick={startApiWork}>音を生成</button>;\n',
            'typescriptreact', 'SoundButton.tsx',
        )
        steps = '\n'.join(result['steps'])
        self.assertIn('入力内L1: `fetch()`', steps)
        self.assertIn('入力内L2: `response.blob()`', steps)
        self.assertIn('入力内L3: 画面の操作に `startApiWork`', steps)

    def test_comments_and_string_examples_are_not_api_calls(self):
        result = explain(
            '// fetch("/ignore")\nconst example = \'fetch("/ignore")\';\n'
            'const response = await fetch("http://localhost:8765/api");',
            'typescript', 'client.ts',
        )
        steps = '\n'.join(result['steps'])
        self.assertNotIn('/ignore', steps)
        self.assertIn('http://localhost:8765/api', steps)

    def test_explicit_c_header_and_additional_languages(self):
        self.assertEqual(normalize_language('c', 'common.h'), 'c')
        self.assertEqual(normalize_language('plaintext', 'common.hpp'), 'cpp')
        for lang, filename, code, name in (
            ('c', 'main.c', 'int main(void) { return 0; }', 'main'),
            ('cpp', 'win.cpp', 'LRESULT CALLBACK WndProc(HWND hwnd) { return 0; }', 'WndProc'),
            ('go', 'main.go', 'package main\nfunc main() {}', 'main'),
        ):
            with self.subTest(language=lang):
                result = explain(code, lang, filename)
                self.assertIn(name, result['rough_meaning'])

    def test_partial_python_selection_and_analysis_limit(self):
        result = explain('    def start():\n        return 1\n')
        self.assertIn('start', result['rough_meaning'])
        result = explain(' ' * 60_001 + 'def hidden(): pass')
        self.assertNotIn('hidden', result['rough_meaning'])
        self.assertIn('解析範囲を制限', result['rough_meaning'])


    def test_v54_go_and_cpp_flow_and_start_line(self):
        go_code = (
            'package main\n'
            'func serve() error {\n'
            '    http.HandleFunc("/api/ping", handlePing)\n'
            '    defer cleanup()\n'
            '    if err != nil { return err }\n'
            '    go backgroundSync()\n'
            '    return nil\n'
            '}\n'
        )
        go_res = explain(go_code, 'go', 'server.go', start_line=40)
        go_steps = '\n'.join(go_res['steps'])
        self.assertEqual(go_res['engine_version'], 'v54')
        self.assertIn('L40〜L47', go_steps)
        self.assertIn('L42: `/api/ping`', go_steps)
        self.assertIn('L43: `defer cleanup(...)`', go_steps)
        self.assertIn('L44: `err != nil`', go_steps)
        self.assertIn('L45: ゴルーチン', go_steps)

        cpp_code = (
            'LRESULT CALLBACK WndProc(HWND hwnd, UINT msg, WPARAM wp, LPARAM lp) {\n'
            '    switch (msg) {\n'
            '    case WM_PAINT:\n'
            '        auto p = std::make_unique<int>(42);\n'
            '        MessageBoxW(hwnd, L"Hi", L"To", MB_OK);\n'
            '        return 0;\n'
            '    }\n'
            '}\n'
        )
        cpp_res = explain(cpp_code, 'cpp', 'win.cpp', start_line=10)
        cpp_steps = '\n'.join(cpp_res['steps'])
        self.assertIn('L12: Windowsメッセージ `WM_PAINT`', cpp_steps)
        self.assertIn('L13: `std::make_unique<int>`', cpp_steps)
        self.assertIn('L14: Win32 API `MessageBoxW()`', cpp_steps)

    def test_v54_diagnostic_advice_generation(self):
        result = explain(
            'import missing_pkg\nprint(unknown_var)\n',
            'python',
            'broken.py',
            diagnostics=[
                {'line': 1, 'message': "No module named 'missing_pkg'", 'severity': 'error'},
                {'line': 2, 'message': "Name 'unknown_var' is not defined", 'severity': 'error'},
            ],
        )
        advice = result['detailed_explanation']['diagnostic_advice']
        self.assertEqual(len(advice), 2)
        self.assertIn('L1 の診断に対するヒント:', advice[0])
        self.assertIn('L2 の診断に対するヒント:', advice[1])
        self.assertIn(advice[0], result['detailed_explanation']['watchouts'])

@unittest.skipUnless(all(importlib.util.find_spec(name) for name in ('fastapi', 'httpx')),
                     'Installing FastAPI and httpx enables HTTP tests')
class VSCodeBridgeTests(unittest.TestCase):
    def test_health_and_compatibility_of_card(self):
        from fastapi.testclient import TestClient
        from examples.vscode_explainer.server import app

        with TestClient(app) as client:
            self.assertEqual(client.get('/api/vscode/health').json()['status'], 'ok')
            payload = {'filename': 'app.go', 'language': 'go', 'code': 'package main\nfunc main() {}'}
            response = client.post('/api/vscode/explain-card', json=payload)
            self.assertEqual(response.status_code, 200)
            body = response.json()
            self.assertEqual(body['status'], 'success')
            self.assertEqual(body['code'], payload['code'])
            self.assertEqual(body['explanation']['engine'], 'to-model-local')
            self.assertIn('main', body['explanation']['tldr'])
            self.assertEqual(client.post('/api/vscode/explain-card', json={'code': ''}).status_code, 422)
