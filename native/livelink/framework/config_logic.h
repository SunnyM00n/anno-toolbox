/* The settings overlay's pure parts (config.c): which keys a branch's overlay may set, which line answers a key (the
   player's ini line wins over the overlay's), and the overlay read from the branch record's `library.settings`
   object. No engine call; config_test.c covers it. */
#ifndef HLIB_CONFIG_LOGIC_H
#define HLIB_CONFIG_LOGIC_H

#include "util.h"

#define CFO_MAX 160 /* overlay keys, as many as the ini holds (MAX_INI) */

/* safe mode: the ini's switch, or Shift held at the start. sampled (-1 none) is what the process's attach saw, which
   the redirect already acted on, so it stands over Shift's state now */
int cfo_safe_mode(int ini, int sampled, int shift_now);

/* 0 for a key the player alone decides: safe mode and the lifecycle switch itself */
int cfo_key_allowed(const char *key);

enum { CFO_FROM_INI = 0, CFO_FROM_OVERLAY = 1 };
/* The line that answers key: the ini's under key, then the ini's under old_key (an earlier spelling, 0 none), then
   the overlay's under each. Its index in its table and *from (CFO_FROM_*), -1 when none has it. */
int cfo_pick(const HlibIniPair *ini, int nini, const HlibIniPair *overlay, int noverlay, const char *key,
             const char *old_key, int *from);

/* what a read of the overlay took and left */
typedef struct {
    int taken;   /* pairs in the overlay */
    int refused; /* keys the player alone decides (cfo_key_allowed) */
    int bad;     /* a value that is no string, number or true/false, or a key or value too long */
    int cut;     /* pairs over max */
    char first_refused[48];
} CfoCounts;
/* The overlay from the object at [obj, end) ({"trees": 1, "fleet": "on", "logistics": true}): a number's text, a
   string's, true as "1" and false as "0". A key named twice takes its last value. The pairs read. */
int cfo_overlay_parse(const char *obj, const char *end, HlibIniPair *out, int max, CfoCounts *c);

#endif
