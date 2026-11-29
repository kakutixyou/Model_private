"""Connect the existing To /api/vscode/explain-card route to To-model."""
from to_model.vscode_explainer import build_multilang_explanation

__all__ = ['build_multilang_explanation']
