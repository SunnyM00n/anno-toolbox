"""The questions the UI editor asks to make a custom property or a binding: a name and a type, a source, an operator
and a target each chosen from what the open file offers.

``ask_property(parent)`` gives ``(name, type, code, default)``; ``ask_binding(parent, own, top)`` gives
``(source, operator hash, target)``; ``ask_bind_read(parent, element)`` the built-in property to bind a read path
into. Each answers None when the user cancels. docs/apps/ui-editor.md "Bindings".
"""

from __future__ import annotations

from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..formats import phoenixfields
from ..infra.i18n import N_, tr
from ..uiengine import bindings, bindoffers, elements, operators
from ..uiengine.inspectdata import real

TITLE = N_("ui.dialog_title")
PROPERTY_KINDS = ["Boolean", "Int32", "Float32", "String", "Vector2", "Vector3", "Event", "Action"]


def ask_property(parent: QWidget) -> tuple[str, int, int, object] | None:
    """A custom property's name and type: (name, property type, value type code, default value)."""
    name, accepted = QInputDialog.getText(parent, tr(TITLE), tr("ui.custom_propertys_name"))
    if not accepted or not name:
        return None
    kind, accepted = QInputDialog.getItem(parent, tr(TITLE), tr("ui.its_type"), PROPERTY_KINDS, 2, False)
    if not accepted:
        return None
    return property_spec(name, kind)


def property_spec(name: str, kind: str) -> tuple[str, int, int, object]:
    """The custom property `name` of the type called `kind` (one of `PROPERTY_KINDS`): (name, property type, value type code,
    default value)."""
    property_type = {type_name: type_id for type_id, type_name in phoenixfields.ENUMS["PropertyType"].items()}[kind]
    code = phoenixfields.TYPE_CODES.get(property_type, 0)
    default = {phoenixfields.BOOL: False, phoenixfields.I32: 0, phoenixfields.FLOAT: 0.0, phoenixfields.STRING: "", phoenixfields.VEC2: (0.0, 0.0),
               phoenixfields.VEC3: (0.0, 0.0, 0.0)}.get(code)  # fmt: skip
    return name, property_type, code, default


def ask_binding(parent: QWidget, own: dict[int, tuple[str, int]], top: elements.SElement | None):
    """A binding from a source to a target through an operator: (source, operator hash, target)."""
    source = choose_end(parent, tr("ui.the_source"), own, top)
    if source is None:
        return None
    ops = [
        f"{operator_entry.name} ({tr(operators.FAMILY_LABELS[operator_entry.family])}: {tr(operator_entry.description)})"
        + (f" - {tr('ui.risky_in_mod_files')}" if operators.is_risky(operator_entry.hash_hex) else "")
        for operator_entry in operators.OPERATORS.values()
    ]
    chosen_operator, accepted = QInputDialog.getItem(parent, tr(TITLE), tr("ui.the_operator"), ops, 0, False)
    if not accepted:
        return None
    target = choose_end(parent, tr("ui.the_target"), own, top, has_targets=True)
    if target is None:
        return None
    return source, list(operators.OPERATORS)[ops.index(chosen_operator)], target


def choose_end(parent: QWidget, what: str, own: dict[int, tuple[str, int]], top: elements.SElement | None,
               has_targets: bool = False) -> bindings.SEndSpec | None:  # fmt: skip
    """One end of a binding, picked from the file's own properties, its elements' built-in properties (actions only
    as targets, events only as sources) and a typed constant (sources only)."""
    choices: list[tuple[str, bindings.SEndSpec]] = (
        [] if has_targets else bindoffers.engine_choices(parent)
    )  # reuse first
    choices += [(f"own.{name}", bindings.SEndSpec("own", name=name)) for name, _t in own.values()]
    for element in top.walk() if top else []:
        if element.kind == "template" or not element.guid:
            continue
        for builtin in phoenixfields.builtins_of(element.kind):
            if (
                builtin.kind == "property"
                or (builtin.kind == "action" and has_targets)
                or (builtin.kind == "event" and not has_targets)
            ):
                choices.append((f"{element.name}.{builtin.name}", bindings.SEndSpec.on(element, (builtin.uid,))))
    if not has_targets:
        choices.append((tr("ui.a_constant"), bindings.SEndSpec("constant")))
    declared: list[str] = []

    def declare(prefill: str) -> str | None:
        from . import modelpage

        made = modelpage.declare(parent, prefill[4:] if prefill.startswith("own.") else prefill)
        if made:
            declared.append(f"own.{made}")
        return made

    can_declare = hasattr(parent, "m_own_model")  # a window that keeps the fields of ours: one code path declares them
    text = _pick(parent, what, [choice[0] for choice in choices], declare if can_declare else None)
    if text is None:
        return None
    spec = dict(choices).get(text)
    if spec is None and text in declared:
        spec = bindings.SEndSpec("own", name=text[4:])
    if spec is not None and spec.kind == "constant":
        value, accepted = QInputDialog.getText(parent, tr(TITLE), tr("ui.constant_number_text"))
        if not accepted:
            return None
        try:
            float(value)
        except ValueError:  # not a number at all: a text constant
            return bindings.SEndSpec("constant", value=(phoenixfields.STRING, value), ptype=4)
        try:
            return bindings.SEndSpec("constant", value=(phoenixfields.FLOAT, real(value)), ptype=3)
        except ValueError:  # nan, inf or beyond float32: the game cannot hold it, neither as a number nor as a text
            QMessageBox.warning(parent, tr(TITLE), tr("ui.value_not_read_numbers_x"))
            return None
    return spec


def _pick(parent, what: str, labels: list[str], declare=None) -> str | None:
    """One of ``labels`` (or a typed one); with ``declare`` a "New field..." button beside the list, which makes the field
    (``declare(text typed)`` gives its name) and selects it."""
    if declare is None:
        text, accepted = QInputDialog.getItem(parent, tr(TITLE), what, labels, 0, True)
        return text if accepted else None
    dialog = QDialog(parent)
    dialog.setWindowTitle(tr(TITLE))
    combo = QComboBox()
    combo.setEditable(True)
    combo.addItems(labels)
    button = QPushButton(tr("ui.new_field"))

    def made() -> None:
        name = declare(combo.currentText())
        if name:
            combo.addItem(f"own.{name}")  # i18n: ok
            combo.setCurrentIndex(combo.count() - 1)

    button.clicked.connect(made)
    row = QHBoxLayout()
    row.addWidget(combo, 1)
    row.addWidget(button)
    buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    layout = QVBoxLayout(dialog)
    layout.addWidget(QLabel(what))
    layout.addLayout(row)
    layout.addWidget(buttons)
    return combo.currentText() if dialog.exec() == QDialog.DialogCode.Accepted else None


def ask_bind_read(parent: QWidget, element: elements.SElement):
    """The built-in property of ``element`` a field the file reads is bound into, None when cancelled."""
    properties = [builtin for builtin in phoenixfields.builtins_of(element.kind) if builtin.kind == "property"]
    name, accepted = QInputDialog.getItem(
        parent,
        tr(TITLE),
        tr("ui.bind_into_names", name=element.name),
        [builtin.name for builtin in properties],
        0,
        False,
    )
    return next(builtin for builtin in properties if builtin.name == name) if accepted else None
