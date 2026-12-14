/* The enum shim's library side: a game's own values - its factions and session kinds - as keys of one table, so no
   module reads an engine region value or matches a faction's name. The core holds the lookups only; the game's unit
   registers its table (shim_register_*), and the mod's data carries the same table in its `enum_shim` block
   (hlib_shim_check compares them). Pure: no game dependency. shim_test.c covers it. */
#ifndef HLIB_SHIM_H
#define HLIB_SHIM_H

#include <stddef.h>
#include <stdint.h>

/* the factions: the order of the registered rows is the index every module uses (0 first); never reordered */
enum { HLIB_SHIM_MAX_FACTIONS = 8 };
typedef struct {
    const char *key; /* the key the mod's data uses */
    const char *tag; /* the short word a giver or a notification of the game carries (the key's stem) */
} HlibFactionRow;
void hlib_shim_register_factions(const HlibFactionRow *rows, int n); /* the strings must outlive the library (static) */
int hlib_faction_count(void);
const char *hlib_faction_key(int f);   /* NULL out of range */
const char *hlib_faction_label(int f); /* the key for a log line: "?" out of range, never NULL */
const char *hlib_faction_tag(int f);   /* NULL out of range */
int hlib_faction_by_key(const char *s, size_t n);       /* the whole word is the key: its index, -1 none */
int hlib_faction_by_tag(const char *s, size_t n);       /* the word begins with a tag, -1 none ("Tycoon Quest Giver" -> Tycoons) */
int hlib_faction_by_tag_exact(const char *s, size_t n); /* the word is a tag, -1 none */
/* the factions of a text of keys separated by spaces ("Ecos Tycoons"), as bits (1 << index); unknown words add nothing */
uint8_t hlib_faction_mask(const char *s, const char *end);
/* the key of a level name that is a key and its digits ("Ecos2", "Techs"), NULL for any other name */
const char *hlib_faction_of_level(const char *level);

/* the session kinds (our own); a game registers each one's key and the region asset its own data names for a session of that kind */
enum { HLIB_SESSION_SURFACE = 0, HLIB_SESSION_KINDS = 1 };
void hlib_shim_register_session_kind(int kind, const char *key, uint32_t game_region);
const char *hlib_session_kind_key(int kind);
/* the region asset the kind's sessions name: the helper's own (own_region) or, with use_game_region set, the one the
   game's own data names; 0 for an unknown kind */
uint32_t hlib_session_region_asset(int kind, int use_game_region, uint32_t own_region);
/* 1 when `asset` is the region asset of a session kind (any kind) */
int hlib_session_is_region(uint32_t asset, uint32_t own_region);

/* the mod data's `enum_shim` block against the registered table: 1 equal, 0 differs, -1 the block is absent */
int hlib_shim_check(const char *json, size_t len);

#endif
