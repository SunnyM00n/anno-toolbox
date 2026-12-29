"""Printing a page of ``report`` (HTML): to a printer through the system's print dialog, or into a PDF file.

``print_html(parent, html, pdf=None)`` prints; with ``pdf`` it writes that file and asks nothing (a test, "Print
to PDF"). Returns whether anything was printed. A ``QPrinter`` is made only when the print dialog will be shown: on
Windows it opens the system's default printer, which may be a network printer that is switched off.
"""

from __future__ import annotations

from pathlib import Path

from PySide6.QtGui import QGuiApplication, QPageSize, QPdfWriter, QTextDocument
from PySide6.QtPrintSupport import QPrintDialog, QPrinter

PDF_DPI = 300  # the file's resolution; the page is A4


def _is_offscreen() -> bool:
    return QGuiApplication.platformName() == "offscreen"


def choose_printer(printer: QPrinter, parent) -> bool:
    """Ask the person for a printer (the system's print dialog). The one place that opens it, so a test patches it as it
    patches a file dialog; with no screen (the offscreen platform) nobody could close the dialog: nothing is asked."""
    if _is_offscreen():
        return False
    return QPrintDialog(printer, parent).exec() == QPrintDialog.DialogCode.Accepted


def print_html(parent, html: str, pdf: Path | None = None) -> bool:
    page = QTextDocument()
    page.setHtml(html)
    if pdf is not None:  # a file: no printer is touched
        writer = QPdfWriter(str(pdf))
        writer.setResolution(PDF_DPI)
        writer.setPageSize(QPageSize(QPageSize.PageSizeId.A4))
        page.print_(writer)
        return True
    if _is_offscreen():
        return False
    printer = QPrinter(QPrinter.PrinterMode.HighResolution)
    if not choose_printer(printer, parent):
        return False
    page.print_(printer)
    return True
