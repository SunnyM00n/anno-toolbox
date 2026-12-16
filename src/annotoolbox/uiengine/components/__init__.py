"""Components whose properties the game computes: one module per kind, registered in ``lookup``.

- ``core``: what a kind is (``SComponentKind``) and how it reads its inputs (``SComponentView``).
- ``lookup``: the engine's entry points; the engine names no kind itself.
- ``mathcomponent``, ``numbertostring``, ``imagesizeinfo``, ``icontypeinfo``: outputs from the component's inputs.
- ``selection``: SelectionGroup and SelectionItem.
- ``indexexposer``: what a list tells its items (DynamicInteractiveWidgetIndexUpdater and -Exposer).
- ``textresolver``, ``colortheme``, ``buttonconverter``, ``tutorial``: the data components with a value the preview can
  know; ``backgroundhint``: the backdrop a scene asks for (read, not drawn).
- ``randomvalue``, ``mousehandlerposition``, ``positioning``: values of the running game (a ``Generate``, the pointer,
  the placing: Play mode and ``uiengine/positions`` give them); the kind says what it waits for (``lookup.PENDING``).
- The component GUIDs 117 has no behaviour for have no module: they are in no kind (docs/ui/117/components.md).

docs/ui/117/components.md "Computed components".
"""
