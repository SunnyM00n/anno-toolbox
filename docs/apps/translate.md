# Translating the Toolbox

The Toolbox's own interface, every window, menu, tool tip, dialog and message, is in English and German. Anyone can add
a language or improve one. The **Translate** window shows the interface's texts in several languages side by side, lets
you edit all of them in place, checks them as you type and writes your own language files. It does not edit a game's
texts: that is the Texts app ([`text-editor.md`](text-editor.md)).

## Switch it on

Translate is an **optional app**: it comes with the Toolbox but is off until you switch it on, so it does not clutter
the switcher for people who never translate.

1. Open **Tools > Apps > Manage apps...** (or *Manage apps* under the app switcher).
2. Select *Translate*. Its status reads *Off (optional)*, and the last column describes it in one line.
3. Click the switch button. *Translate* appears in the switcher at once, no restart needed, and stays on from then on.
   Click the button again to switch it off. The change then takes effect at the next start.

The window opens from the switcher and stays open while you work in the other apps.

## The table

One row per text, one column per language you show. The first column is the text's ID (its section, then its name), the
next is the **source language** (English unless you choose another), then the other languages in order.

- **Languages** (toolbar, View) is a list of check boxes: show or hide any language. Your choice is kept for next time.
- **Source** picks the language the others are measured against. It is read only; *View > Edit the source language* makes
  it editable too.
- Click a cell and type, or press F2 or Enter, or double-click. Every language is editable at the same time. A count's two
  forms (singular and plural) are written in one cell, joined by ` | `. A line break is shown as ` ↵ `.
- **Enter** commits the cell and edits the one below it, **Tab** and **Shift+Tab** go to the next and the previous cell
  you can edit, **Esc** leaves the cell as it was.
- **Ctrl+F** goes to the search box. The search covers the IDs and the texts of the languages shown.
- **F3** (*Edit > Next untranslated*) goes to the next empty cell in the languages shown and starts editing it.

### What a cell tells you

A cell that needs a look has a tint and a small mark, and its tool tip says why. The mark is there so that the colour is
not the only hint.

| Mark | State | Meaning |
|---|---|---|
| ∅ | missing | the language has no text for it, and the program shows the source's |
| ✗ | problem | the `{places}` or a count's shape differ from English's (see the checks below) |
| = | same as the source | the text is the source's: an untranslated copy, or a word that is the same in both |
| ↔ | much longer | the text is much longer than the source's, so it may not fit |
| ● | changed | the text differs from what is on disk |

The **Show** filter keeps only the rows where a language other than the source has that state: *Missing*, *Same as the
source*, *Too long for the source*, *Changed*, *With problems*, or *Unused* (nothing in the program names the text). A
second filter keeps one section.

*Unused* and the places where a text is used (`file:line`) are known only when the program's sources are there, that is in
a clone of the repository. An installed program has no sources, and the window says so.

## Editing and the checks

The checks run as you type, on the cell you are in; the **Details** panel below the table lists them and shows the text
as the program would show it (places as their names, the access key underlined):

- the `{places}` in braces must be the English text's, no more and no fewer (the program fills them in, for example a
  name or a number), and a brace that is meant literally is written twice. A C-style place such as `%s` or `%d` must match
  too,
- the access-key `&` marks must match the English text's count and not exceed one,
- a space at an end that English does not have, and a double space,
- a count needs its two forms, and a text that is no count needs one.

The Texts app's checks add the markup tags and the line breaks. An empty cell takes the text out: it is then missing, and
the program shows the source's.

**Undo and redo** (Ctrl+Z, Ctrl+Y) cover every edit in every language, one step per cell; an import is one step.
*Copy the source* (Ctrl+Shift+C) starts a cell from the source's text, and *Revert this text* puts the cell back as it is
on disk.

## Save

*File > Save all* (Ctrl+S) writes **every language with changes at once**. A language that has unsaved changes shows a `*`
in its column header, and the window's title shows one too.

- **Places are checked first.** If a changed text has other `{places}` than English or a wrong shape, the window lists
  the texts and asks: *Go to the first* or *Save anyway*. The program would show English for such a text.
- **From an installed program** the shipped files stay as they are. Saving writes your changes to your own language
  files, `<settings folder>/lang/<code>.json`, which is `%LOCALAPPDATA%/anno-toolbox/lang/` on Windows and
  `~/.config/anno-toolbox/lang/` on Linux. The environment variable `ANNO_TOOLBOX_LANG_DIR` names another folder. A file
  holds only the texts that differ from the shipped ones, and the program reads it on top of the shipped file.
- **From a clone of the repository** saving writes into the language files of the program itself
  (`src/annotoolbox/infra/lang/<code>.json`).

Closing the window with unsaved changes asks *Save*, *Discard* or *Cancel*.

A saved change shows in every window opened from then on. A window that is open keeps its texts until the program is
started again.
A text in your file with other `{places}` than the program passes does not crash it: the English text is shown instead.

## A new language

*File > New language...* asks for the language's code (two or three letters, lower case, `pt-br` is allowed) and its
name in its own words. The new language is shown at once, with no texts: every cell is missing until you translate it.
Settings > General > *Language* offers a language once it has texts. The choice takes effect the next time an app is
started.

## Send in your translation

1. Translate, and save.
2. *File > Export the language file for the repository...* writes the whole language as `<code>.json` in the layout the
   repository wants (the language the cursor is in). First it checks that every `{place}` and every count's shape match
   English, and asks before it writes a file that does not. It also says how many IDs are still missing: English shows
   for those.
3. Attach that file to a new issue, or put it into `src/annotoolbox/infra/lang/` in a pull request. The issue tracker is
   linked from Help > About.

*Export the changes as a file...* writes only your changes, to send a partial translation or to share it with someone
who has the same program.

For a translation tool of your own, *Export the shown rows...* (CSV, XLIFF or PO) and *Import a translation file...*
exchange the table in those formats, as the Texts app does. An import fills the language of the cell you are in.

## Show a text in the Toolbox

- **Show in the Toolbox** (a button, View, F5) finds the window or menu entry that shows the selected text. It switches
  to the app, raises its window and flashes an orange outline. A menu entry opens its menu and marks the entry (Esc closes
  it).
- **Pick** is the other way round. While the window is open, Ctrl+click on any text of the Toolbox does not act: it
  selects that text in the table, and clears the filters if they hide it.

The jump finds what is on screen now. A text of a dialog that is not open, of an app whose page was never made or a
message shown once is not found, and the status line then names the places in the sources, to open that window and try
again. Two texts with the same words are both candidates, and the first match is shown. A text built from several IDs,
or a game's own name, is not one of the Toolbox's and is ignored.

Next: [The UI editor: the interface files of every game](ui-editor.md). See also: [The text editor (the Texts app)](text-editor.md), [The app API: add your own app to the Toolbox](../reference/app-api.md).
