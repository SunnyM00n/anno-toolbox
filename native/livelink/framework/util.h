/* Pure helpers with no game or Windows dependency, so the host tests can exercise them: util.c (format, ini, small
   numbers), sessrec.c (per-session records), savebuf.c (save blocks), pathtext.c (paths, text, hashes), textscan.c
   (the mods' files), modprofiles.c, detmath.c. */
#ifndef HLIB_UTIL_H
#define HLIB_UTIL_H

#include <stdarg.h>
#include <stdint.h>
#include <stddef.h>
#include "shim.h" /* the factions and session kinds: shim.c */

/* Bounded formatting with the C library's rules (floats, %lld / %llu, %p): always NUL-terminated, returns the
   length written, cut at cap - 1. Every log line goes through it. */
int hlib_vformat(char *out, int cap, const char *fmt, va_list ap);
#ifndef HLIB_FMT /* the analysers check the format against its arguments (also set in hlib.h) */
#ifdef __clang__
#define HLIB_FMT
#define HLIB_PRINTF(fmt_at, args_at) __attribute__((format(printf, fmt_at, args_at)))
#else
#include <sal.h>
#define HLIB_FMT _In_z_ _Printf_format_string_
#define HLIB_PRINTF(fmt_at, args_at)
#endif
#endif
int hlib_format(char *out, int cap, HLIB_FMT const char *fmt, ...) HLIB_PRINTF(3, 4);

/* A script number as an integer: 0 for NaN, clamped to the type's range (the plain cast of a NaN or a huge double is undefined). */
int hlib_int_of(double v);
int64_t hlib_id_of(double v);
uint32_t hlib_u32_of(double v);

/* A table that grows by doubling: room for need records of size bytes at *p (capacity in *cap, 32 at the first
   growth); 0 when memory runs out, the table untouched. */
int hlib_grow(void **p, int *cap, int need, size_t size);
/* hlib_grow for a typed array: arr is the pointer itself (d->items), the record size is the one it points to, so a
   size that does not fit the array cannot be written. */
#define HLIB_GROW(arr, cap, need) hlib_grow((void **)&(arr), (cap), (need), sizeof(*(arr)))

/* A qsort/bsearch comparator named name for records of type T, ordered by one field read as type ty (uint32_t for a
   GUID): ascending, equal keys equal. */
#define HLIB_CMP_FIELD(name, T, field, ty)                                   \
    static int name(const void *a, const void *b) {                          \
        ty x = ((const T *)a)->field, y = ((const T *)b)->field;             \
        return x < y ? -1 : x > y;                                           \
    }

/* The same ordered by two fields (the first, then the second), and a plain array of ty (a uint32_t array: hlib_cmp_u32). */
#define HLIB_CMP_FIELDS2(name, T, f1, f2)                                                                         \
    static int name(const void *a, const void *b) {                                                               \
        const T *x = (const T *)a, *y = (const T *)b;                                                             \
        return x->f1 != y->f1 ? (x->f1 < y->f1 ? -1 : 1) : (x->f2 < y->f2 ? -1 : x->f2 > y->f2);                 \
    }
#define HLIB_CMP_VALUE(name, ty)                                             \
    static int name(const void *a, const void *b) {                          \
        ty x = *(const ty *)a, y = *(const ty *)b;                           \
        return x < y ? -1 : x > y;                                           \
    }
/* lo = the first index of the sorted array arr[0..n) whose field is not below key (n when none): the place of a key, or
   where it goes in. key is read on every step, so it must be a plain expression. */
#define HLIB_LOWER_BOUND(lo, arr, n, field, key)                  \
    do {                                                          \
        int hi_ = (n);                                            \
        (lo) = 0;                                                 \
        while ((lo) < hi_) {                                      \
            int mid_ = ((lo) + hi_) / 2;                          \
            if ((arr)[mid_].field < (key)) (lo) = mid_ + 1;       \
            else hi_ = mid_;                                      \
        }                                                         \
    } while (0)

/* A byte writer for the save blocks: a failed growth sets bad and every later put is ignored. hlib_buf_done gives
   the block (malloc'd, its length in *len), or NULL when it is bad. */
typedef struct {
    uint8_t *p;
    size_t n, cap;
    int bad;
} HlibBuf;
void hlib_buf_put(HlibBuf *b, const void *d, size_t n);
uint8_t *hlib_buf_done(HlibBuf *b, size_t *len);
/* The reader of a block written that way, from its start: {block, length}. get: n bytes into d, zeros and bad past
   the end, and every later get the same. take: the next n bytes in place, NULL (and bad) past the end. */
typedef struct {
    const uint8_t *p;
    size_t n, at;
    int bad;
} HlibRd;
void hlib_rd_get(HlibRd *r, void *d, size_t n);
const uint8_t *hlib_rd_take(HlibRd *r, size_t n);
uint32_t hlib_rd_u32(HlibRd *r);
/* The head of a block: its magic, then its version when version is not 0, then its record count when count is not NULL
   (set only on success). 1 when all were read and the magic and version are the ones asked for. */
int hlib_rd_head(HlibRd *r, uint32_t magic, uint32_t version, uint32_t *count);
/* A save block's tagged records, each {u16 tag, u16 length, payload}. next: the record at *at, *at moved past it: 1
   read, 0 the block's end, -1 a record cut short. */
void hlib_buf_rec(HlibBuf *b, uint16_t tag, const void *payload, uint16_t len);
int hlib_rec_next(const uint8_t *b, size_t len, size_t *at, uint16_t *tag, uint16_t *n, const uint8_t **q);

/* The library's ini: one key=value per line; a UTF-8 BOM, blanks around key and value and '#' / ';' comment
   lines are allowed. Returns the pairs read (up to max); *cut = 1 when lines with a pair were left over. */
typedef struct {
    char key[48];
    char value[96];
    unsigned char used, warned;
} HlibIniPair;
int hlib_ini_parse(const char *text, HlibIniPair *out, int max, int *cut);
int hlib_ini_bool(const char *v);            /* 1/on/true/yes 1, 0/off/false/no 0, anything else -1 */
int hlib_same_word(const char *a, const char *b); /* 1 when equal but for the case of ASCII letters */
int hlib_ini_int(const char *v, int *out);   /* a decimal number or a switch word (1/0); 0 when neither */

/* Per-session records: each record starts with this head. A module's cap on records (MAX_SESSIONS) is [I]: 16 by
   default, far above the sessions a game keeps open, and fewer where a record is large. The slot of key among the n records (stride bytes
   each); with create a new one takes the next free place or, when all max are taken, the least recently used
   (*reused = 1: the caller frees its old content). The caller fills a new record. -1 when absent or key 0. */
typedef struct {
    void *key;
    uint32_t used;
} HlibSessHead;
/* a module's record table: its records, their stride, the count in use, the most there are and the use clock */
typedef struct HlibSessTable {
    void *records;
    size_t stride;
    int *n;
    int max;
    uint32_t *clock;
    void (*reset)(void *rec, int reused); /* a new record: clear it (frees what a reused one held); its head is stamped after */
    int *log_n;                           /* hlib_sess_get: the counter of the "sessions kept" line, with tag and what */
    const char *tag, *what;
} HlibSessTable;
/* How a lookup treats the table. USE finds and stamps the use clock (a find is a use), CREATE finds or claims a place and,
   with every place held, takes over the least recently used record. FIND only finds, leaving the use order alone (a read from the UI
   must not keep a session alive). CREATE_NO_TAKEOVER claims a free place but, with every place held by a live session,
   answers -1 instead of dropping one. */
enum { HLIB_SESS_USE = 0, HLIB_SESS_CREATE = 1, HLIB_SESS_FIND = 2, HLIB_SESS_CREATE_NO_TAKEOVER = 3 };
/* the index of key's record by a mode above: a new one is reset, then stamped with key and the use clock; -1 when absent
   (USE, FIND), when the table is full of live sessions (CREATE_NO_TAKEOVER) or key is 0; *reused (may be NULL) tells a
   live record was taken over. The caller indexes its own array with it, so the record keeps its type and bounds (the
   analyzers lose both through a void *). */
int hlib_sess_take(const HlibSessTable *t, void *key, int mode, int *reused);
/* The pass that does a module's game-wide work when the game step is not live: the lowest session that has passes
   (areas), the same on every peer, since it reads the game second of each session's last pass and not who is open.
   A session with no buildings never passes, so it never holds the work. */
#define HLIB_GW_SESSIONS 64
#define HLIB_GW_WINDOW 2 /* game seconds a session's last pass still counts */
typedef struct {
    long long last[HLIB_GW_SESSIONS]; /* the game second of each session's last pass, 0 none */
} HlibGamePass;
/* sid passes at game second `sec` (>0); 1 when it is the lowest session that passed within the window */
int hlib_game_wide_pass(HlibGamePass *g, int sid, long long sec);
int hlib_sess_slot(const HlibSessTable *t, void *key, int create, int *reused);
int hlib_sess_slot_mode(const HlibSessTable *t, void *key, int mode, int *reused); /* hlib_sess_slot by an HLIB_SESS_ mode */

/* The sessions of the running game a module has seen (max places, NULL free), for state that belongs to the game
   and not to one session: note a key once; drop one at its session's end and learn how many are left (0: the game
   is over). */
void hlib_keys_note(void **keys, int max, void *key);
int hlib_keys_drop(void **keys, int max, void *key);

/* A resend or poll at a wall-time pace: 1 while `last` (the tick of the last one, 0 none yet) is less than `ms` old, so
   the caller waits; it sets `last = now` itself when it goes on. */
static inline int hlib_pace_waits(unsigned long long last, unsigned long long now, unsigned long long ms) {
    return last && now - last < ms;
}

int hlib_cmp_u32(const void *a, const void *b); /* for qsort and bsearch over uint32_t */
int hlib_clamp(int v, int lo, int hi);
#define HLIB_CMD_ARG_MAX 4095 /* a synced command's argument: 12 bits (hlib.h hlib_command_send) */
/* [I] A walk over an engine list or table stops here, far above any seen in game: a longer one is a broken or a
   changed layout and must end the walk instead of looping. */
#define HLIB_WALK_MAX 4096

/* A bounded wait for engine state that is not ready yet (a component walk that answered -1): HLIB_WAIT_READY when
   ready, else HLIB_WAIT_AGAIN (try at the next frame or step) until max tries were spent, then HLIB_WAIT_GIVE_UP;
   *tries counts the tries that were not ready. */
enum { HLIB_WAIT_READY = 0, HLIB_WAIT_AGAIN = 1, HLIB_WAIT_GIVE_UP = 2 };
int hlib_wait_step(int ready, int *tries, int max);

/* Per-island turns of a pass on the upkeep pass, which comes once per island area with that area's buildings only: a
   clock per area, so one island's call cannot use up another island's turn. An area is due when it is new, when
   `period` ms of game time passed since its last turn or when the clock went back; the turn is then taken. A full
   table forgets the area whose turn is oldest. */
#define HLIB_AREA_CLOCKS 128
typedef struct {
    int area;
    long long last_ms;
} HlibAreaClock;
typedef struct {
    HlibAreaClock c[HLIB_AREA_CLOCKS];
    int n;
} HlibAreaClocks;
/* 1 when due (the turn is taken; *dt the ms since the last turn, 0 at the first), 0 not yet */
int hlib_area_due(HlibAreaClocks *k, int area, long long now, long long period, long long *dt);

/* The areas of one pass call, each decided once: the first object of an area takes its turn, the others follow. */
#define HLIB_CALL_AREAS 64
typedef struct {
    int n;
    int area[HLIB_CALL_AREAS];
    signed char due[HLIB_CALL_AREAS];
    long long dt[HLIB_CALL_AREAS];
} HlibCallAreas;
int hlib_call_due(HlibCallAreas *c, HlibAreaClocks *k, int area, long long now, long long period);
/* 1 when the area took its turn in this call; *dt (may be 0) its time since the last turn */
int hlib_call_took(const HlibCallAreas *c, int area, long long *dt);
/* The two walks of an upkeep call over its components (engine_object.c). First: every object decides its island's turn
   (hlib_call_due); 1 when any island of session sid took its turn. Second: hlib_call_next gives the next object, from *i
   on, that stands on an island of sid whose turn this call took (*area its area); NULL when none is left. */
int hlib_call_turns(HlibCallAreas *due, HlibAreaClocks *clk, void *const *comps, int n, int sid, long long now, long long period);
void *hlib_call_next(void *const *comps, int n, int *i, int sid, const HlibCallAreas *due, int *area);
/* ms of a turn for the step: dt as hlib_area_due gives it (0 at an area's first turn), `first` then, and at most max */
long long hlib_turn_ms(long long dt, long long first, long long max);
/* A hash of a few counts: a log line of an island is written when it differs from the one written last. */
unsigned hlib_hash_ints(const int *v, int n);
#define HLIB_NOTES 64
typedef struct {
    int n;
    int area[HLIB_NOTES];
    unsigned hash[HLIB_NOTES];
} HlibNotes;
/* 1 when the counts v[0..nv) of the area differ from the ones noted last (or it has none yet), and notes them; a full
   table says 1 without noting. The module writes its line on a 1. */
int hlib_note_changed(HlibNotes *t, int area, const int *v, int nv);

/* Text scanning shared by the readers of the mods' files */
/* 1 when a trimmed line [a, b) of a text file says nothing: it is empty or a # comment */
static inline int hlib_line_skipped(const char *a, const char *b) { return a == b || *a == '#'; }
const char *hlib_find(const char *p, const char *end, const char *s); /* the first s in [p, end), 0 none */
/* where the asset that starts at p ends (the next top-level asset, its ModOp's end or end): a ModOp holds one asset or
   many, and an unlock list's <Asset> items have no Template */
const char *hlib_asset_end(const char *p, const char *end);
/* the text of <tag>..</tag> in [p, end): its start and end, 0 when absent */
int hlib_xml_span(const char *p, const char *end, const char *tag, const char **b, const char **e);
/* a number in <tag>..</tag> (1 and *out set; 0 when the tag is absent, longer than 40 characters or no number) and its
   text (1 and out set; 0 when the tag is absent or the text does not fit cap with its end, never cut) */
int hlib_xml_double(const char *p, const char *end, const char *tag, double *out);
int hlib_xml_text(const char *p, const char *end, const char *tag, char *out, int cap);
/* AssetPools of an assets text (<Template>AssetPool</Template>, its <AssetList> of <Asset>GUID</Asset> items): an unlock
   list may name a pool where it once named the buildings. scan appends the pools of one text (any ModOp layout); find
   gives a pool by its GUID; expand gives what a GUID stands for: a pool's members (a pool inside a pool is opened one
   level, a deeper one stays a name), else the GUID itself. pools_seen (may be NULL) gets the pool GUIDs met on the way. */
typedef struct {
    uint32_t guid;
    int n;
    uint32_t *member;
} HlibPool;
typedef struct {
    HlibPool *pool;
    int n, cap;
} HlibPools;
int hlib_pools_scan(HlibPools *ps, const char *xml, size_t len); /* pools added */
const HlibPool *hlib_pool_find(const HlibPools *ps, uint32_t guid);
int hlib_pool_expand(const HlibPools *ps, uint32_t guid, uint32_t *out, int max, uint32_t *pools_seen, int max_seen, int *nseen);
void hlib_pools_free(HlibPools *ps);
/* The same answer for many bytes of one text: scan collects the <AssetList> spans once (O(text)), in asks by binary search.
   A span runs from an opening tag's end to the next closing tag's end. */
typedef struct {
    const char **b, **e;
    int n, cap;
} HlibListSpans;
int hlib_list_spans_scan(HlibListSpans *s, const char *xml, size_t len); /* spans found, -1 when out of memory */
int hlib_list_spans_in(const HlibListSpans *s, const char *p);
void hlib_list_spans_free(HlibListSpans *s);
/* the text of the element a path of names names ("Values/Ark/MoveTool"), each one a top-level child of the one before
   (the first of [p, end) at its top level): a tag of the same name inside another block is not taken. 0 when absent */
int hlib_xml_path(const char *p, const char *end, const char *path, const char **b, const char **e);
/* the GUID of the nearest GUID="n" before p (at most window bytes back, not before start), 0 none */
uint32_t hlib_guid_before(const char *start, const char *p, int window);
/* The GUID of the asset a block stands in: the <GUID> of the nearest enclosing <Asset> before p (not before start, at most
   HLIB_ASSET_WINDOW bytes back; the first <GUID> after the asset's opening), 0 when p is in no asset (a closing </Asset> comes
   first) or the asset names none. A reader of an asset table (whole <Asset> nodes) takes its GUID here. */
#define HLIB_ASSET_WINDOW 65536
uint32_t hlib_asset_guid(const char *start, const char *p, int window);
/* The GUID of the asset a block belongs to, in either shape the readers meet: the enclosing <Asset>'s <GUID>, else the
   GUID="n" of a ModOp that adds it ("hlib_asset_guid" first), 0 when neither names one. */
uint32_t hlib_block_guid(const char *start, const char *p);
/* a record of a table sorted by GUID whose first field is the GUID, 0 none */
const void *hlib_by_guid(const void *sorted, int n, size_t stride, uint32_t guid);
/* The numbers and lists of an asset's XML. int: blanks, a sign and digits of [b, e), 0 when there are none. num:
   <tag>'s number in [p, e), dflt when absent. item: the next <Item>..</Item> from *p, *p moved past it; 0 at the end.
   nested: a tag's span like xml_span, but one that holds tags of its own name; after (may be 0): past its end. */
long long hlib_xml_int(const char *b, const char *e);
long long hlib_xml_num(const char *p, const char *e, const char *tag, long long dflt);
int hlib_xml_item(const char **p, const char *e, const char **b, const char **ie);
int hlib_xml_nested(const char *p, const char *e, const char *tag, const char **b, const char **ie, const char **after);
/* JSON of the mods' data files, read in place: the value after "key": in [p, e) (0 when absent); the end of the
   value at p (an object or array past its closing bracket, a string past its quote, a number at its delimiter);
   the members of the object at p one by one (the key copied, its value; the position after it, 0 at the end). */
const char *hlib_json_value(const char *p, const char *e, const char *key);
/* 1 when the NUL-terminated text names key as a quoted key */
int hlib_json_has(const char *text, const char *key);
const char *hlib_json_end(const char *p, const char *e);
const char *hlib_json_next(const char *p, const char *e, char *key, int cap, const char **value);
long long hlib_json_int(const char *p, const char *e);
/* The readers the logic files build their tables with. elem: the next element of the array at p (p moves on; 0 at its
   end). num: a member's number, dflt when it is absent or not one. str: a member's string copied (cut to cap). arr: a
   member's array (0 when absent), its end in *end. ints: the numbers of the array at v into out, up to max; how many. */
const char *hlib_json_ws(const char *p, const char *e); /* p past blanks and line ends */
const char *hlib_json_elem(const char *p, const char *e, const char **v);
long long hlib_json_num(const char *obj, const char *e, const char *key, long long dflt);
void hlib_json_str(const char *obj, const char *e, const char *key, char *out, int cap);
const char *hlib_json_arr(const char *obj, const char *e, const char *key, const char **end);
/* A name that goes into a command string (an ambient): letters, digits and _, 1 to cap - 1 of them. Anything else, or one
   that does not fit (never cut: a cut name is another name), gives "" and 0. */
int hlib_json_name(const char *obj, const char *e, const char *key, char *out, int cap);
int hlib_json_ints(const char *v, const char *e, int *out, int max);

enum { HLIB_WORLD_UNKNOWN = 0, HLIB_WORLD_OURS = 1, HLIB_WORLD_VANILLA = 2 };

/* Classify a GUID against an inclusive [first,last] range; 0 (no GUID) stays unknown. */
int hlib_world_of(uint32_t guid, uint32_t first, uint32_t last);
/* the same over two spans: ours in either (a family with a second sub-block) */
int hlib_world_of2(uint32_t guid, uint32_t first, uint32_t last, uint32_t first2, uint32_t last2);

/* Copy a UTF-16 run into an ascii buffer, non-ascii -> '?', always NUL-terminated; returns length. */
int hlib_u16_to_ascii(const uint16_t *p, size_t n, char *out, int cap);

/* Case-insensitive compare of a UTF-16 run (length n) against a NUL-terminated UTF-16 string,
   treating '\\' and '/' as equal. 1 on full match. */
int hlib_u16_path_eq(const uint16_t *p, size_t n, const uint16_t *cstr);

/* Last path component of an ascii string (after the final / or \\). */
const char *hlib_tail(const char *p);
/* the file name of path up to its first '.', cut to cap - 1 and terminated; its length */
static inline int hlib_stem(const char *path, char *out, int cap) {
    const char *t = hlib_tail(path);
    int n = 0;
    while (t[n] && t[n] != '.' && n < cap - 1) out[n] = t[n], n++;
    if (cap > 0) out[n] = 0;
    return n;
}

/* A decimal number from the mods' text, always with a point whatever the locale (strtod's rules otherwise: blanks,
   sign, digits, fraction, exponent); *end = s when there is no number. */
double hlib_strtod(const char *s, const char **end);
double hlib_atof(const char *s);
/* sin, cos and acos from additions and products only: the same bits on every machine (the C library's may take
   a CPU-dependent path), for values that feed the simulation. Error below 1e-15 over the angles used. */
double hlib_sin(double x);
double hlib_cos(double x);
double hlib_acos(double x);

/* The session watch's records, one per session slot (the slot the context itself names): the key, the context,
   the last game time seen. A key seen at another slot is the same session moved (its state is kept); a new key at
   a slot ends the key that was there; nothing else ends a key here (the engine's close and a load do,
   hlib_life_close). What a note did: */
typedef struct {
    void *key, *ctx;
    long long last;
} HlibLifeSlot;
typedef struct {
    void *ended;    /* the key a new key replaced at the slot, 0 none */
    int moved_from; /* the slot the key was seen at before, -1 none */
    int fresh;      /* the key is new to the watch */
} HlibLifeEvent;
#define HLIB_LIFE_SLOTS 64
void hlib_life_note(HlibLifeSlot *slots, int sid, void *key, void *ctx, long long now, HlibLifeEvent *ev);
void *hlib_life_close(HlibLifeSlot *slots, int sid, void *key); /* the key cleared (that slot's when key 0) */

/* Draws for work on one area. The engine steps the areas of a session as parallel jobs, so a shared generator
   would hand out its numbers in thread order. A draw here depends only on synced inputs: the area, the purpose
   (stream), the session's game time and the draw's index among that area's draws of that stream at that time;
   the cursor (one per area and stream, in the caller's own record) counts the index and restarts at a new time.
   Peers get the same numbers whatever order the areas run in. */
typedef struct {
    long long time;
    uint32_t idx;
} HlibRngCursor;
/* The game salt: one value per game (rngsalt.c says where it comes from and how it is saved) mixed into every draw,
   so a new game deals other numbers; 0, the value before a game set one, leaves the draws as they were. Not
   thread-safe: rngsalt.c holds a lock around these; hlib_rng_mix reads the salt alone. A salt is FORMING from the
   first map until a session steps, RUNNING after (a session added to a running game cannot change it). */
enum { HLIB_SALT_NONE, HLIB_SALT_FORMING, HLIB_SALT_RUNNING };
uint32_t hlib_rng_salt(void);
int hlib_rng_salt_state(void);
uint32_t hlib_rng_salt_of(uint32_t map_seed, uint32_t session);
/* A new session's map: the salt of the lowest session GUID while forming (the same on every peer whatever order the
   sessions load in); 1 when this map's was taken. sessions_alive: how many sessions are stepping now. */
int hlib_rng_salt_from_map(uint32_t map_seed, uint32_t session, int sessions_alive);
/* A save's block (present) or its absence: the salt is the save's. 1 when it is news (first, or a different value). */
int hlib_rng_salt_restore(uint32_t salt, int present);
void hlib_rng_salt_running(void); /* a session stepped */
void hlib_rng_salt_clear(void);   /* the game is over */
uint32_t hlib_rng_mix(uint32_t area, uint32_t stream, long long time, uint32_t idx, uint32_t upper); /* < upper */
uint32_t hlib_rng_draw(HlibRngCursor *c, uint32_t area, uint32_t stream, long long time, uint32_t upper);

/* 32-bit FNV: the start value and the prime. One FNV-1a step over a whole word, and FNV-1a over n bytes, both
   continuing h (HLIB_FNV_OFFSET to start). Inline, so a logic file's test needs no other source. */
#define HLIB_FNV_OFFSET 2166136261u
#define HLIB_FNV_PRIME 16777619u
static inline uint32_t hlib_fnv1a_word(uint32_t h, uint32_t v) { return (h ^ v) * HLIB_FNV_PRIME; }
static inline uint32_t hlib_fnv1a_bytes(uint32_t h, const void *data, size_t n) {
    const uint8_t *b = (const uint8_t *)data;
    for (size_t i = 0; i < n; i++) h = hlib_fnv1a_word(h, b[i]);
    return h;
}
/* The key of a map set or an area: FNV-1a over the name in ASCII lower case with '/' for '\'; 0 for an empty or
   missing one. The mod's data and the library's lookups meet in it. */
static inline uint32_t hlib_set_key(const char *name) {
    uint32_t h = HLIB_FNV_OFFSET;
    int any = 0;
    for (const unsigned char *c = (const unsigned char *)name; c && *c; c++, any = 1)
        h = hlib_fnv1a_word(h, (uint32_t)(*c == '\\' ? '/' : (*c >= 'A' && *c <= 'Z' ? *c + 32 : *c)));
    return any ? h : 0;
}
/* Wwise names a bank and an event by the FNV-1 hash (multiply, then xor) of its name in ASCII lower case. */
static inline uint32_t hlib_wwise_id(const char *name) {
    uint32_t h = HLIB_FNV_OFFSET;
    for (const unsigned char *c = (const unsigned char *)name; c && *c; c++)
        h = (h * HLIB_FNV_PRIME) ^ (uint32_t)(*c >= 'A' && *c <= 'Z' ? *c + 32 : *c);
    return h;
}
/* FNV-1a over 32 bits of input, for deterministic per-(seed,area,fertility) draws that must be the
   same on every peer and across a reload. */
uint32_t hlib_fnv1a_u32(uint32_t seed, uint32_t value);
/* FNV-1a over a whole NUL-terminated text (the settings digest) */
uint32_t hlib_fnv1a_text(const char *s);
/* A long "k=v k=v ..." text in log lines: the length of its next piece of at most max characters, cut after a blank
   (a word longer than max is cut at max); 0 at the end. */
int hlib_text_piece(const char *text, int max);

/* Participant kinds as the game's profile type numbers them; the AI ones are the second and third parties. */
enum { HLIB_PK_HUMAN = 0, HLIB_PK_SECOND = 1, HLIB_PK_THIRD = 2, HLIB_PK_VIRTUAL = 3 };
int hlib_kind_is_ai(int kind);
/* The humans the multiplayer refusals count: those read, plus every participant that could not be read (its asset not
   found, as while an asset reload keeps the lookups off); a list that is there but cannot be read counts as two. */
int hlib_human_tally(int list_broken, int humans, int unreadable);

/* The asset reload's pending state (engine_assets.c): 1 while it holds. One whose engine start line was not seen lapses after
   max_ms (a lost line cannot keep the lookups dark); once the engine began its rebuild only the end line ends it. */
int hlib_reload_holds(int pending, int started, uint64_t since_ms, uint64_t now_ms, uint64_t max_ms);

/* Difficulty rank of a rival from the GUIDs of its asset and its bases (nearest first): the first one
   that is one of the three difficulty templates gives 0 easy, 1 medium, 2 hard; none gives -1. */
int hlib_rival_rank(const uint32_t *chain, int n, uint32_t easy, uint32_t medium, uint32_t hard);

/* Mod profiles. profile.txt names the active profile; profiles/<name>.txt lists one mod per line ('#' in front
   disables, "EnableNewMods" lets unlisted mods in). The switch records the profile it replaced in a comment
   line of profile.txt, so going back needs no file of its own. */
int hlib_profile_active(const char *text, char *out, int cap);   /* the ActiveProfile value, "" when none */
int hlib_profile_previous(const char *text, char *out, int cap); /* the recorded profile, -1 when none */
/* 1 when the list enables mod_id: listed without '#', or unlisted while new mods are on and it is present */
int hlib_profile_enables(const char *list, const char *mod_id, int present);
/* profile.txt with ActiveProfile set to name and previous recorded (0 or "" records none); the length or -1 */
int hlib_profile_rewrite(const char *text, const char *name, const char *previous, char *out, int cap);

/* mod-loader.log as the game's loader writes it at every start: 1 mod_id is among the enabled mods, 0 it is not,
   -1 the list is not complete (no "Enabled mods:" summary yet); *count the summary's number, -1 without it. */
int hlib_loader_log_enables(const char *log, const char *mod_id, int *count);
/* 1 when a path (UTF-16, n units; the engine keeps config paths lower case with forward slashes) holds dir (lower
   case, forward slashes), written in either case with either slash */
int hlib_u16_path_has(const uint16_t *s, size_t n, const char *dir);

/* Assets named <prefix><source guid>_<name> (<prefix><name> without one): the GUID an asset was made from. The scan
   reads <GUID>n</GUID><Name>..</Name> pairs of an assets.xml text and returns how many assets with a source GUID it
   found (up to max); ours is the asset's own GUID. */
typedef struct {
    uint32_t ours, source;
} HlibSourcePair;
int hlib_scan_sources(const char *text, size_t len, const char *prefix, HlibSourcePair *out, int max);

/* The game time a session context gives, as the engine's Maintenance tick reads it: the context's own clock, but in
   states 5 and 6 the game clock (global_ms, -1 when unknown); no context or state 8 (none): -1. */
long long hlib_game_time_pick(int has_ctx, int state, long long ctx_ms, long long global_ms);

/* The cost meter: per module lock its calls, the time inside and waiting for the lock (microseconds) since the
   last report. The line names the busiest (most time inside first) up to top, those with at least min_us. */
typedef struct {
    const char *name;
    long long calls, inside_us, wait_us, max_us;
} HlibPerfRow;
int hlib_perf_line(HlibPerfRow *rows, int n, int top, long long min_us, int seconds, char *out, int cap);

/* A list of steps run one after the other, each under its own guard (hlib_guarded): a fault in one is logged under its name
   and the next one still runs. Returns how many faulted. The core's shared installs use it (guard.c). */
typedef struct {
    const char *name;
    void (*fn)(int arg);
} HlibGuardStep;
int hlib_guard_each(const HlibGuardStep *steps, int n, int arg);

#endif
