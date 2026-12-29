"""File > Export of the object builder: the open object, as it is edited now (unsaved edits included), as one glTF of
its assembled meshes or as its files into a folder.

``CExportMenu(window, menu)`` is the entry; the window gives the menu. The scene is built from a snapshot of the edits,
the glTF by ``exporting.assembly`` and the files by ``modelkit.widgets.exportdialog.CExportRun``, all off the window's thread, with
progress on the status line or a progress dialog; what a glTF cannot carry is in the report the run ends with.
docs/apps/object-builder.md "Export".
"""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from PySide6.QtWidgets import QFileDialog

from ..exporting import assembly, run
from ..infra.buildcache import write_atomic
from ..infra.i18n import N_, number, tr, trn
from ..modelkit.widgets.exportdialog import CExportRun
from ..suite.background import CJobTalk, CStopped
from ..suite.widgets import inform, widgets
from . import objexport

APP = "objects"  # the key of the remembered folder in the settings
TITLE = N_("objects.export_model_title")


class CExportMenu:
    """The two entries and the job under way. While one runs, both are off and the status bar's Stop ends it."""

    def __init__(self, window, menu) -> None:
        self.m_window = window
        self.m_talk: CJobTalk | None = None
        self.m_model_action = menu.addAction(tr("objects.export_model"), self.export_model)
        self.m_files_action = menu.addAction(tr("objects.export_files"), self.export_files)
        self.m_stop_button = widgets.stop_button(window, self.stop)

    # shared
    def _say(self, text: str) -> None:
        self.m_window.statusBar().showMessage(text, 15000)

    def _set_busy(self, is_busy: bool) -> None:
        self.m_model_action.setEnabled(not is_busy)
        self.m_files_action.setEnabled(not is_busy)
        self.m_stop_button.setVisible(is_busy and self.m_talk is not None)

    def _end_job(self) -> None:
        """The job is over: the entries are on again and the talk of a glTF job is released."""
        talk, self.m_talk = self.m_talk, None
        self._set_busy(False)
        if talk is not None:
            talk.deleteLater()

    def _folder(self) -> str:
        return str(self.m_window.m_settings.apps.get(APP, {}).get("export_folder", ""))

    def _remember(self, folder: Path) -> None:
        self.m_window.m_settings.apps.setdefault(APP, {})["export_folder"] = str(folder)

    def _object(self):
        """The open object; None, with the status line saying so, when there is none."""
        object_doc = self.m_window.m_object_doc
        if object_doc is None:
            self._say(tr("objects.export_open_first"))
        return object_doc

    def _build_scene(self, object_doc, work_name: str, then: Callable) -> None:
        """Build the object's scene as the 3D view assembles it now, from a snapshot of the edits, on a thread; the
        walking figures are put in when shown and ``then(scene, files)`` runs on the window's thread. A config that
        does not read is said on the status line and nothing is exported."""
        window = self.m_window
        options, files = window.options(), object_doc.snapshot()
        self._set_busy(True)
        self._say(tr("objects.export_working", mesh=work_name))

        def done(result) -> None:
            if isinstance(result, Exception):  # an edit that leaves the config unreadable: said, nothing exported
                self._end_job()
                self._say(tr("objects.config_not_draw", kind=type(result).__name__, error=result))
                return
            window.m_figures.graft(result, object_doc)
            then(result, files)

        window.m_background.run(lambda: object_doc.scene(options, files), done)

    def stop(self) -> None:
        """End the glTF job at its next mesh."""
        if self.m_talk is not None:
            self.m_talk.stop()

    # the glTF
    def export_model(self) -> None:
        """Ask for the file, then make the glTF of the assembled object on a thread."""
        window = self.m_window
        object_doc = self._object()
        if object_doc is None:
            return
        stem = object_doc.main.asked.rsplit("/", 1)[-1].rsplit(".", 1)[0]
        chosen, _filter = QFileDialog.getSaveFileName(
            window, tr(TITLE), str(Path(self._folder()) / f"{stem}.glb"), tr("objects.export_gltf_filter")
        )
        if not chosen:
            return
        target = Path(chosen)
        self._remember(target.parent)
        talk = self.m_talk = CJobTalk(window)
        talk.said.connect(self._say)
        self._build_scene(
            object_doc, target.name, lambda scene, files: self._assemble(object_doc, scene, files, target, talk)
        )

    def _assemble(self, object_doc, scene, files, target: Path, talk: CJobTalk) -> None:
        """The scene is built: its meshes into one glTF, written beside ``target``, on a thread."""
        placed, notes = objexport.placements(
            scene, object_doc.document("ifo") is not None, object_doc.document("fc") is not None
        )

        def work():
            made = assembly.assemble(
                files,
                placed,
                target.name,
                run.SOptions(),
                lambda mesh: talk.say(tr("objects.export_working", mesh=mesh)),
            )
            for name, body in made.files.items():
                write_atomic(target.parent / name, body)
            return made, len(placed)

        self.m_window.m_background.run(work, lambda result: self._model_done(result, target, notes))

    def _model_done(self, result, target: Path, notes: list[str]) -> None:
        self._end_job()
        if isinstance(result, CStopped):
            self._say(tr("objects.export_stopped"))
            return
        if isinstance(result, Exception):
            self._say(tr("objects.export_model_failed", why=f"{type(result).__name__}: {result}"))
            return
        made, count = result
        report = [*notes, *made.notes]
        if made.status == "failed" or not made.files:
            self._say(tr("objects.export_model_failed", why=report[-1] if report else ""))
        elif report:
            self._say(tr("objects.export_model_notes", count=number(count), path=target, notes=number(len(report))))
        else:
            self._say(trn("objects.export_model_done", count, shown=number(count), path=target))
        if report:
            self.show_report("\n".join(report))

    def show_report(self, text: str) -> None:
        """The notes of an export: what was left out and why."""
        inform.tell(self.m_window, "objects-export", "warning", tr("objects.export_left_out"), text)

    # the files
    def export_files(self) -> None:
        """Ask for the folder, then export the object's files (the edited ones as edited) with the index."""
        object_doc = self._object()
        if object_doc is None:
            return
        folder = QFileDialog.getExistingDirectory(self.m_window, tr("common.export_into"), self._folder())
        if not folder:
            return
        target = Path(folder)
        self._remember(target)
        own = object_doc.object_files()
        self._build_scene(object_doc, target.name, lambda scene, files: self._list_files(scene, files, own, target))

    def _list_files(self, scene, files, own: list[str], folder: Path) -> None:
        """The scene is built: the files it names are looked up on a thread, then exported."""
        self.m_window.m_background.run(
            lambda: objexport.referenced_files(scene, files, own),
            lambda paths: self._export_paths(paths, files, folder),
        )

    def _export_paths(self, paths, files, folder: Path) -> None:
        if isinstance(paths, Exception):
            self._end_job()
            self._say(tr("objects.export_model_failed", why=f"{type(paths).__name__}: {paths}"))
            return
        options = run.SOptions(should_force=True)  # an export again replaces the earlier one, the edited files included
        export = CExportRun(files, paths, set(objexport.FILE_FORMATS), options, folder, self.m_window)
        export.done.connect(lambda finished: self._files_done(finished, folder))
        export.start()

    def _files_done(self, finished, folder: Path) -> None:
        self._end_job()
        written = sum(len(entry.files) for entry in finished.m_entries)
        if finished.m_entries:
            self._say(trn("objects.export_files_done", written, shown=number(written), folder=folder))
        else:
            self._say(tr("objects.export_files_none"))
