/* The game this build of the helper is for: one per build target (build.cmd: the default is Anno 117, "game1800" and
   "game2205" the others). A game header names what is fixed to a game - the user folder under Documents, the pipe,
   the id the welcome gives, the game's own log, the settings file - and says whether the engine side exists
   (G_HAS_ENGINE); the numbers of the game's build, its guard and its targets are in its build header, which
   HLIB_BUILD_HEADER names and targets.h includes. Everything else in the core is the same for every game. */
#ifndef HLIB_GAME_H
#define HLIB_GAME_H

#if defined(HLIB_GAME_1800)
#include "game1800.h"
#define HLIB_BUILD_HEADER "build1800.h"
#elif defined(HLIB_GAME_2205)
#include "game2205.h"
#define HLIB_BUILD_HEADER "build2205.h"
#else
#include "game117.h"
#define HLIB_BUILD_HEADER "build117.h"
#endif

/* 1: a target with no address is logged by name at the start's report; a game header sets 0 when its build lists most
   targets without one (they belong to another game's build) */
#ifndef G_LOG_UNSET_TARGETS
#define G_LOG_UNSET_TARGETS 1
#endif

/* targets a game header adds after targets.h's own: their ids, log names and meta rows; none for most games */
#ifndef G_TARGET_IDS
#define G_TARGET_IDS
#define G_TARGET_NAMES
#define G_TARGET_META
#endif

#endif
