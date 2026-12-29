"""The bus, the smallest form: an app asks the core for a catalogued service by name and gets plain data back.

``provide(name, handler, owner)`` registers the answer to a service of ``suite.apps.services``; ``query(name, payload)``
asks it and returns the answer, both checked against the contract's schemas. A service nobody has provided yet is looked
for in ``suite.apps.serviceproviders`` (the built-in providers, loaded on first use). Asynchronous calls, events,
versions ranges, policies and the swap state of an app are not built: ``docs/toolbox-separation-design.md``, section 4.
"""

from __future__ import annotations

import importlib
from collections.abc import Callable

from . import services

PROVIDERS_MODULE = "serviceproviders"  # beside this module: the built-in providers register themselves there

Handler = Callable[[dict], dict]
g_providers: dict[str, tuple[Handler, str]] = {}  # service name -> (handler, owner)
g_has_loaded_builtin = False


class CServiceError(Exception):
    """A service could not be asked or answered: not catalogued, nobody provides it, or a payload that breaks the
    contract (the message names the service, the owner and the field)."""


def reset() -> None:
    """Forget every provider (tests); the built-in ones load again on the next query."""
    global g_has_loaded_builtin
    g_providers.clear()
    g_has_loaded_builtin = False


def provide(name: str, handler: Handler, owner: str) -> None:
    """Register ``handler(payload) -> answer`` as ``owner``'s answer to the catalogued query ``name``."""
    contract = services.lookup(name)
    if contract is None or contract.kind != services.QUERY:
        raise CServiceError(f"{name!r} is not a catalogued query")
    g_providers[contract.name] = (handler, owner)


def withdraw(owner: str) -> None:
    """Remove everything ``owner`` provides (an app unloading)."""
    for name in [name for name, (_handler, provider) in g_providers.items() if provider == owner]:
        del g_providers[name]


def is_provided(name: str) -> bool:
    """Whether some provider answers ``name`` (the built-in ones included)."""
    _load_builtin()
    contract = services.lookup(name)
    return contract is not None and contract.name in g_providers


def query(name: str, payload: dict) -> dict:
    """Ask the catalogued query ``name``; the answer is plain data. Raises ``CServiceError`` for a service that is not
    catalogued or provided, and for a request or an answer that breaks the contract."""
    contract = services.lookup(name)
    if contract is None or contract.kind != services.QUERY:
        raise CServiceError(f"{name!r} is not a catalogued query")
    _load_builtin()
    if contract.name not in g_providers:
        raise CServiceError(f"nobody provides {contract.ref}")
    handler, owner = g_providers[contract.name]
    if problems := services.validate(payload, contract.request):
        raise CServiceError(f"{contract.ref}, request to {owner}: {'; '.join(problems)}")
    answer = handler(payload)
    if problems := services.validate(answer, contract.response):
        raise CServiceError(f"{contract.ref}, answer of {owner}: {'; '.join(problems)}")
    return answer


def _load_builtin() -> None:
    global g_has_loaded_builtin
    if not g_has_loaded_builtin:
        g_has_loaded_builtin = True
        importlib.import_module(f"{__package__}.{PROVIDERS_MODULE}").register()
