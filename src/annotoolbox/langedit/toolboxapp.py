"""The translation window as an app of the Toolbox, plugged in through the app API like an outside app.

The ``pyproject.toml`` declares it as an entry point of the group ``anno_toolbox.apps`` (the public edition's too);
``suite.apps.appplugins`` finds it at the start. It is a window of its own (``window=True``): it stays open beside the apps
it points into. Its "Show in the Toolbox" jump uses the window and its pages directly (``showin``), which the API
does not promise.
"""

from __future__ import annotations

from ..infra.i18n import N_
from ..suite.appapi import API_VERSION, CAppContext, SExternalApp


def make(context: CAppContext):
    from .langwindow import LangWindow

    return LangWindow(context.shell, context.settings)


def register() -> SExternalApp:
    return SExternalApp(
        key="translate",
        title=N_("translate.switcher"),
        summary=N_("translate.switcher_tip"),
        icon="app_texts",
        api_version=API_VERSION,
        make=make,
        window=True,
        is_default_on=False,  # optional: most people never translate; switched on in Manage apps
    )
