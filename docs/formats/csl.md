# Anno 2070's scripts (`.csl`)

This page is read from the 100 scripts of `data/ai/**` and `data/ai/cslapi.xml` of an installed Complete Edition (base
game, add-on and patches through the overlay, `sources/overlay.py`).
`formats/csl2070.py` reads the language, and `sources/workscripts2070.py` reads the numbers of the work-unit scripts.
None of it is seen in the game yet. A script means what its calls say. What a built-in function does belongs to the
engine, and it is only as clear as `cslapi.xml` makes it.

## What the scripts are

Small cooperative scripts drive 2070's world. A building's `KIModule/ModuleCall` names the modules to start
(`FarmBuilding();Fishery()`, `;`-separated). A module starts others with `#Name(args)`. Each script runs as its own
coroutine that sleeps in game milliseconds.

The scripts steer what moves (the fishing boat, a mine's drone, the felling worker, the carriers, residents, the
supporters, the third-party AI, music) and what repeats (production messages, resident moves). The 100 files by folder:

- `ai/economy`: 18 (production, carriers, residents, monuments).
- `ai/feedback`: 27 (the people and vehicles a building shows, events).
- `ai/supporter`: 6 (doctor, police, fire fighter, repair).
- `ai/thirdparty`: 41 (the AI players, their colonising, their feedback behaviours).
- The rest are single files (`roamer`, `tornado`, `controlmusic`, `animaldolphinswarm`, ...).

The files use the old Windows code page (the German comments hold umlauts). Decode them as `latin-1`.

## The language

C-like, no types except a declaration word, no strings besides names, no arrays beyond `foreach` over a handle list.

| Part | Form |
|---|---|
| Directive (before `module`) | `#Transient` (42 files), `#NoInterruptOnGUIDChange`, `#Interruptable`, `#StartOnGUIDChangeIfNotRunning`, `#EffectModule`; no meaning beyond the name is in the data |
| Module | `module Name(params) { ... }`; the body holds variables, functions and the statements that run when it starts |
| Function | `function f(a, b) { }`, `interruptable function f()` (131 of 229: a swap or a stop may cut it) |
| Variable | `var x`, `var x = expr`; position types `Pos2D` (x, z), `Pos2DDir` (x, z, direction), `Pos3D`, `Pos3DDir` (x, y, z, direction), members read as `p.x` |
| Statements | assignment `= += -= *= /= %=`, `x++` / `x--`, `if` / `else` / `else if`, `while`, `for (i = a to b)` (b inclusive), `foreach (t in list)`, `return`, `break`, `continue`, calls; `;` is optional |
| Expressions | numbers (decimal or `0x`), `"names"`, `true` / `false`, `! - ~`, `* / %`, `+ -`, `< > <= >=`, `== !=`, `&`, `\|`, `&&`, `\|\|`, calls, members, `[i]` |
| Built-ins | `_name(args)`, 423 of them in `cslapi.xml`, 28 of which block (`<sleep>1</sleep>`: `_sleep`, `_gotoMicro`, `_flyGoal`, ...); the first argument of many is the handle (`buildingHID`) the function acts on |
| Constants | the file's `<globalvar>` list (2,188): `_SEQ_WALK01` 1000, `_SEQ_WORK01` 6000, `_REALINT_ONE` 4096, `_feedback_transportation_droneGUID` 20132 (an asset GUID), ... |
| Start another script | `#Module(args)` (fire and forget) and `&Module(args)` (keeps the handle) as a statement |
| Hot swap | `swapscript($Revision: #n $)`: the revision stamp the version control wrote in; it is the number n (0 for a bare `$Revision$`) |

**Units.** A fixed point of 4096 is one tile and one unit of the angle step: `_REALINT_ONE` 4096, `_REALINT_HALF` 2048.
A distance written `_REALINT_ONE * 3` is 3 tiles. A plain number in a distance position (`_getWaterPos(h, pos, 30)`)
is whole tiles. I inferred that from the scripts, not from the engine: every script that means fixed point multiplies by
`_REALINT_ONE`. Times are milliseconds. Animation sequences are numbers (`_SEQ_*`): 1000 + n walk, 2000 stand, 3000 die,
4000 fight, 5000 idle, 6000 + n work (`WORK01` is 6000, `WORK02` 6001), 7000 cheer, 12000 clear fire. A unit's file
(`.cfg`) names the animation each number plays. A sequence's *length* (`_getSequenceDuration`) comes from that animation,
not from the script.

`cslapi.xml` isn't well-formed XML (a parameter is written `<&pos>`), so `csl2070.read_api` reads it by pattern. For each
function it gives `name`, `id`, whether it blocks, the parameter names and sometimes a one-line doc. The parameter list
doesn't always count the object handle the call is made on (`_shakeTree` is called with seven arguments and lists six).
Use the list for the names, not for the arity.

## The reader

```
from annotoolbox.formats import csl2070 as csl
api = csl.read_api(tree.read_text("data/ai/cslapi.xml", "latin-1"))
script = csl.load(tree.read_text("data/ai/feedback/fishery.csl", "latin-1"), api)
script.sleeps("main")            # [(Event, ms | None), ...] in running order, functions called are followed
script.values("cutTime")         # [2270, 3150]: every number a variable is given, None if one is not a constant
script.calls("_getWaterPos")     # every call with its arguments; script.folded(event) turns them into numbers
script.strings("_getDummyPosition")   # ['ship', 'harbour_0']
```

`parse` returns the syntax tree (`Module`, `Function`, statement and expression classes). `Script` answers the questions:

- `fold` evaluates an expression of literals, constants and single-valued variables. It returns `None` for anything the
  game decides (a call's result, a position).
- `events(function)` lists the calls in running order, with the conditions they sit under (as text) and whether a loop
  contains them.
- `all_events` lists the calls of the whole file once.

All 100 shipped scripts parse. The reader doesn't run anything and doesn't know what a built-in does.

## Anno 1404 and 1701

These games use the same language in an older form. Read from the History Editions: 1404's 539 scripts with Venice, its own
`cslapi.xml` and the add-on's, and 1701's 274. All of them parse and fold. 2070 no longer writes these forms:

| Form | Where | Reads as |
|---|---|---|
| `&x` as an argument: an out-parameter (`_AIGetWarehouseAIPoint(id, i, &x, &z)`) | 187 scripts of 1404, 14 of 1701 | `Unary("&", Name("x"))`; it folds to nothing |
| `var x, y, z`, `var chance[3]` | 109 scripts of 1701 declare several names at once; 1 of 1404 and 3 of 1701 an array | one `Var` per name; an array's size in `Var.size` |
| `interruptable module`; `framemodule` (the music scripts) | 70 of 1404; 2 of 1404, 6 of 1701 | `Module.interruptable`, `Module.kind` |
| `switch (x) { case 0: ... break  default: ... }`, `case 0: { ... }` | 6 of 1404 | the `if` / `else` chain it decides: a case's closing `break` dropped; a case without one falling into the next isn't followed |
| `patchSwap(8, 9) { ... }` after the module: what a hot swap from revision 8 to 9 sets | 1404's music script | `Module.patches`: (the call, its statements) |
| a bare `return` before dead code (`return` then `#Event(...)`) | 1701 | `Return()` |

## The work-unit scripts

`workscripts2070.read(tree)` returns the numbers of four work-unit scripts, read from the files:

| Script | Reads | Value (this install) |
|---|---|---|
| `feedback/fishery.csl` (module `Fishery`, started with the fishery's `FarmBuilding`) | dummies; search radius; work; sleeps | creates the boat (`Farm/FarmerGUID`) at the building's dummy `ship` (index -1), sails to `harbour_0` (index 0), asks `_getWaterPos(building, pos, 30)` for water within **30**, goes there, plays work `6000` for **twice** its length, comes back backwards; no water: sleeps **30000**; between trips **10000** |
| `feedback/minefeedback.csl` (`MineFeedback`) | drone asset; dummies; sleeps | `_feedback_transportation_droneGUID` = **20132**; flies from the pickup station's dummy `drone` (index 0) to the **mine's own** dummy `drone` (index 0) at that dummy's height, hovers **4000**, flies back (walk sequence 1001, out 1000), sleeps **3000**, fades; waits **10000** between flights while producing |
| `economy/lumberjack.csl` (`Lumberjack`, the saw mill's `FarmerGUID`) | stand-off; tree fall; chopping; sleeps | stops **half a tile** (`2048 / 4096`) in front of the tree towards the building; two chopping variants (work `6000`, first hit **2270**; `6001`, **3150**), selected at random; shakes the tree (speed 1820, duration 700); the tree starts to fall when the work sequence has **2000** left, falls for `treeFallingTime` **1200**, fades after **6200**, sinks for **4200** (`fall + 3000`), is freed **6000** later; no tree or no dying object: **30000** |
| `economy/treefarmer.csl` (`TreeFarmer`, the nursery) | stand-off; sleeps | stands half a tile before the planting spot (`_getPlantPos`), plays `6000` (but sleeps the length of `6001`), plants, plays `6002` for its length; no spot: **30000**; then waits (1 s polls) for the next production |

Where a script sleeps a sequence's length (`_getSequenceDuration(SEQ)`), the time is the animation's. The reader takes it
from the unit's `.cfg` and animation file, not from the script. So the lumberjack's whole work is its sequence's length:
`cutTime` + `length - cutTime - 2000` + `2000`. There is no 4-second nursery rest: the nursery's drone waits until
`_getLastProduction` changes. If a script has another shape, the reader returns `None` for that part and says so in
`warnings`.

## What the scripts leave to other files

- **Drone position per site:** the mine drone's target is the site's own dummy `drone` index 0 (in the mine's `.ifo`).
  The station end is the station's `drone` dummy.
- **Fishing grounds:** at each trip, 2070 asks the engine for water within 30 tiles of the building. The script holds no
  water position.
- **Tree timings:** the lumberjack script's times are above. The *regrowth* rules aren't in a script: the engine grows
  trees, and `treefarmer.csl` only plants where `_getPlantPos` finds a spot.

See also: [File formats](README.md).
