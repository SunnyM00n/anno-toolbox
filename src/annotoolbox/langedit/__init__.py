"""The translation window: the Toolbox's own interface strings (``infra/lang/*.json``) edited side by side, checked as
they are typed, saved into the checkout's files or, in an installed program, into the user's override file.

Start at ``langwindow.LangWindow`` (opened from the Toolbox's switcher, "Translate"). The parts, each one job (no Qt
unless said):

- ``langcheck``: what is wrong with a translated text (places, access keys, spaces, markup), and the preview
- ``langdoc``: the languages' strings, the edits, the filters, the save, the export and the new language
- ``locate``: a text on screen to the string ids it can be, and back (the language's own texts as patterns)
- ``showin`` (Qt): the widget or menu entry that shows an id, flashed in the running Toolbox, and the Ctrl+click select
- ``langwindow`` (Qt): the window

docs/tool-suite.md section 25 ("The translation window") is the design and the user's guide.
"""
