# Grouping the Gallery by widget type (design)

This is a design for one step of the UI app's Gallery: grouping widget files by the widget type they declare. I describe
what the game's files give, what they leave out, the options, my choice and what is still open. Nothing here is built,
except the Gallery's grouping by name and by use.

## What the Gallery does today

The Gallery ([`../apps/ui-editor.md`](../apps/ui-editor.md), "The Gallery") shows every widget file of the game and the
project as a thumbnail, together with the four basic kinds and the Widget Library's items. It groups them by name and by
the scenes that use them.

It reads a file's widget type from the index of which file places which. A file whose users carry no instance name is a
type file, and the file that names it declares that type. The search finds a widget type's name where the Widget Library
has one.

A check on a sample of 150 widget files found two gaps:

- In Anno 117, a large part of the files declare no widget type. They are plain compositions of instances.
- 28 files named a type that the Widget Library's table didn't resolve by the key the Gallery used.

A group "by type" built on that key would leave those files without a name. The grouping rule needs a reading of the type
files first.

## What the game's files give

Anno 117 ships the types as files. The Gallery can read all of the following without a table of its own.

| What | Where it is | How much |
|---|---|---|
| The type files | one file per type in the studio's generated folder | 42 |
| A type's identity | its GUID; its properties' IDs are the same in every file that uses it | all |
| A type's parent | `ParentWidgetType`; a type may be abstract (`IsAbstract`) | all |
| A type's properties | name, ID, kind of value, default, whether it is public | all |
| A type's name and a description | the Widget Library's description files, one per described type | 16 of 42 |
| Which files name a type | the widget files' `WidgetType` field | 691 of 3,269 widget and scene files |
| The Widget Library's own folders | the library's data | 32 widget types listed |

The files don't give you:

- **A name for 26 of the 42 types.** No file names them. Only the GUID identifies them.
- **A file for four GUIDs that 35 files name.** They are types of the editor's own set, or removed ones.
- **A file under the GUID for two described types.** The descriptions of a dropdown and of a slider belong to GUIDs that
  aren't shipped. The shipped combo box and slider have other GUIDs.
- **What a type does.** The program defines its behaviour and binds it by the GUID. A file only declares properties.

## The options

**A. Group by the type's GUID, with a name where a file gives one.** The Gallery reads every type file once. A widget
file's group is named by the first of these that applies:

1. the type's name, when a description exists,
2. the parent type's name, a comma and the first eight digits of the GUID (for example `4464ab4e`),
3. the digits alone.

A file that declares no type goes into "No widget type". A file that names a type with no file goes into "Type not
shipped", with the GUID. Nothing is invented: if no file gives a name, the Gallery doesn't make one up.

**B. Group by the parent chain.** The groups are the roots of the type tree (the button family, the list family and so
on), with the types as subgroups. This works without names, because the chain is data. It shows more structure and fewer
groups, but a root without a description is unnamed again.

**C. Name the types by hand.** A table of names for the 26 unnamed types, chosen from their properties and the instances
that use them. It reads best. The Toolbox would mark such a name as its own and never present it as a game name. The
table is a hand-made list, and it has to follow every update of the game.

**D. Leave it.** Keep the grouping by name and by use.

## Recommendation

I recommend **A**, with **B** as the second level of the group header (the chain as the path of the group), and **C** only
as a marked label where nothing else names a type. Here is why:

- A is data from the game's files.
- A matches what the Gallery promises: entries only from the game's files, no hand-made category list.
- A fixes the 28 unresolved files, because it resolves by GUID and not by the library's key.
- The unshipped GUIDs get their own group, so those 35 files aren't lost.

The steps:

1. Read the type files into a table: GUID, parent, abstract flag, properties, description name.
2. Resolve each widget file's declared type by GUID against that table.
3. Group by the described name, else the parent's name and the GUID prefix, else the prefix. "No widget type" and "Type
   not shipped" are fixed groups. The header shows the counts.
4. Let the search take the GUID and the parent's name as well.
5. Give the type's properties to the inspector's help for an instance of that type. The inspector already reads them for
   the property tables.

## Size

I estimate about 4 hours of work:

- 1 hour for a table reader and its failure tests,
- 1.5 hours for the grouping and the headers,
- 1 hour for the search and the inspector's help,
- 0.5 hours for the document.

It depends on nothing else. It can start once nobody is moving the UI app's folder.

## What has to be checked

- The 150-file sample again with A: every file ends up in a group, and the count of "No widget type" plus the groups
  equals the file count.
- The 28 files that weren't resolved: each lands in a named or GUID group.
- The four unshipped GUIDs: 35 files in "Type not shipped".
- A game update changes the groups only through data, with no table of the Toolbox's own to repair.
- Anno 1800 ships no Widget Library. Whether its type files can be read the same way is open. Until then its Gallery
  keeps the grouping by name and by use.

## Open decisions

1. **Names.** Accept option A's rule (a name only where a file gives one), or add C's marked labels for the 26 unnamed
   types? I recommend A now, and C later if the GUID groups read badly.
2. **The parent chain.** Show it in the group header (A with B), or keep a flat list of types? I recommend showing it.
3. **Unshipped types.** One group "Type not shipped", or one group per GUID? I recommend one group per GUID, under a
   common heading.
4. **Order.** By name, or by the number of files in the group? I recommend by name, with the count in the header.

See also: [The UI app](../apps/ui-editor.md), [Phoenix scene format](../formats/phoenix-scene-format.md).
