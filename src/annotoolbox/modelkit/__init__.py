"""The model kit: what every app that shows a model shares - the scene, its drawing, the view widget and its panels.

Qt-free: ``modelscene`` (a model config as a scene), ``motion``, ``clothplay``, ``modelrender`` and its parts
(``modellights``, ``modellut``, ``modelposes``, ``modelshadow``, ``plainshading``, ``viewstate``, ``states``),
``modelfiles``, ``filecheck``, ``figures`` (units' models), ``objdoc`` (an object's document and its scene). Qt:
``modelview`` (the view), ``panels``, ``browser`` with ``foldermodel``, ``renderingmenu``, ``exportdialog``,
``waysdialog``. The viewer, the object builder, the particle editor and the UI editor's world view build on it and
import no other app (``docs/toolbox-separation-design.md``).
"""
