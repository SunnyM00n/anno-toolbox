"""The QRhi device's own calls (render/rhidevice) and the frame's native shading: every caller names the parameters
the called function has."""

from __future__ import annotations

import ast
import inspect
from dataclasses import fields

import pytest

pytest.importorskip("PySide6")

from annotoolbox.paths import REPO_ROOT
from annotoolbox.render.gameshadow import SCascades
from annotoolbox.render.rhidevice import CRhiContext
from annotoolbox.render.shadingnative import CNativeShading


def _calls(method: str):
    """(file name, line, call) of every ``<something>.<method>(...)`` in the package."""
    for path in sorted((REPO_ROOT / "src" / "annotoolbox").rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        if method not in text:
            continue
        for node in ast.walk(ast.parse(text)):
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == method:
                yield path.name, node.lineno, node


@pytest.mark.parametrize("function", [CRhiContext.native_texture, CNativeShading.shade])
def test_every_caller_names_parameters_the_function_has(function):
    known = set(inspect.signature(function).parameters)
    found = list(_calls(function.__name__))
    assert found
    for name, line, call in found:
        wrong = [keyword.arg for keyword in call.keywords if keyword.arg is not None and keyword.arg not in known]
        assert not wrong, f"{name}:{line} passes {wrong}"


def test_every_read_of_a_frames_cascades_names_a_field_they_have():
    known = {field.name for field in fields(SCascades)}
    for path in sorted((REPO_ROOT / "src" / "annotoolbox" / "render").rglob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "cascades":
                assert node.attr in known, f"{path.name}:{node.lineno} reads {node.attr}"
