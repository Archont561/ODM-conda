"""Regression guard for the private Boruszyn trial's replay paths."""
import ast
from pathlib import Path


def test_pixi_project_is_not_overwritten_by_odm_project():
    source = Path('scripts/run_odm_boruszyn_fresh_trial.py').read_text()
    tree = ast.parse(source)
    main = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'main')
    assignments = [node for node in ast.walk(main) if isinstance(node, ast.Name)
                   and isinstance(node.ctx, ast.Store) and node.id == 'project']
    assert len(assignments) == 1
    assert "sha256(project/'pixi.lock')" in source
    assert "odm_project=projects/'boruszyn'" in source
