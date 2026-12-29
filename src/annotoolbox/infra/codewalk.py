"""What the code hash reads of one module's source: its imports, the data it names and the hash of its code.

``analysed`` is the entry; ``buildcache.code_version`` walks the modules with it (docs/build-cache.md, "Rules").
"""

from __future__ import annotations

import ast
import functools
import hashlib

PACKAGE = __name__.partition(".")[0]


def imports(tree: ast.AST, module: str) -> set[str]:
    """Dotted names (without the package) of the package modules the parsed source of ``module`` imports, relative
    (``from ..mod import x``) or absolute (``from annotoolbox.mod import x``); a name may also be an object
    of a module, the caller sorts that out."""
    package = module.split(".")[:-1]
    found: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            found.update(alias.name.partition(".")[2] for alias in node.names if alias.name.startswith(PACKAGE + "."))
            continue
        if not isinstance(node, ast.ImportFrom):
            continue
        if node.level:  # relative: climb level-1 packages from the module's own, then descend node.module
            if node.level - 1 > len(package):
                continue
            base = package[: len(package) - (node.level - 1)] + (node.module.split(".") if node.module else [])
        elif node.module and node.module.split(".")[0] == PACKAGE:
            base = node.module.split(".")[1:]
        else:
            continue
        if base:
            found.add(".".join(base))
        found.update(".".join([*base, alias.name]) for alias in node.names)
    return found


def declared_modules(tree: ast.AST) -> list[str]:
    """The modules a source loads by a computed name (``importlib.import_module``) and lists in its ``CODE_MODULES``
    tuple of dotted names without the package: the walk of ``imports`` cannot see them."""
    found: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "CODE_MODULES" for t in node.targets):
            found += [str(name) for name in ast.literal_eval(node.value)]
    return found


def data_names(tree: ast.AST) -> list[tuple[str, str]]:
    """The data files a module's source names for ``code_version``: ``("format", name)`` for each
    ``format_data("<name>")`` it reads, ``("repo", pattern)`` for each checkout path or pattern of its ``CODE_DATA``."""
    found = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and node.args and isinstance(node.args[0], ast.Constant):
            called = node.func.attr if isinstance(node.func, ast.Attribute) else getattr(node.func, "id", "")
            if called == "format_data" and isinstance(node.args[0].value, str):
                found.append(("format", node.args[0].value))
        elif isinstance(node, ast.Assign) and any(getattr(t, "id", "") == "CODE_DATA" for t in node.targets):
            found += [("repo", str(pattern)) for pattern in ast.literal_eval(node.value)]
    return found


def is_registry(tree: ast.AST) -> bool:
    """Whether a package's ``__init__`` says ``CODE_REGISTRY = True``: it imports its members only to list them (the
    commands, the plugins), so what a module under it runs does not depend on the others; the walk hashes its own code
    but follows none of its imports."""
    return any(
        isinstance(node, ast.Assign)
        and any(getattr(t, "id", "") == "CODE_REGISTRY" for t in node.targets)
        and isinstance(node.value, ast.Constant)
        and node.value.value is True
        for node in ast.walk(tree)
    )


def code_digest(tree: ast.AST) -> str:
    """A hash of the code of a parsed module without its docstrings: comments and layout are not in the tree, so an
    edit to them leaves it as it was."""
    for node in ast.walk(tree):
        if isinstance(node, ast.Module | ast.ClassDef | ast.FunctionDef | ast.AsyncFunctionDef):
            body = node.body
            if body and isinstance(body[0], ast.Expr) and isinstance(body[0].value, ast.Constant):
                if isinstance(body[0].value.value, str):
                    node.body = body[1:] or [ast.Pass()]
    return hashlib.sha256(ast.dump(tree).encode("utf-8")).hexdigest()


@functools.lru_cache(maxsize=2048)
def analysed(source: str, module: str) -> tuple[tuple[str, ...], tuple[tuple[str, str], ...], str]:
    """Its imports, the data it names and the hash of its code, for one module's source (the source is the key)."""
    tree = ast.parse(source)
    followed = () if is_registry(tree) else tuple({*imports(tree, module), *declared_modules(tree)})
    return followed, tuple(data_names(tree)), code_digest(tree)
