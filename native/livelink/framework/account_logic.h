/* The account core: what any game's island, session or participant-pair accounts share, pure. An account is a
   number a set of objects add to or draw on (energy, heat, an eco balance, a transfer between two sessions); a
   system keeps one record per account kind and scope and its own rules over it. This file holds the parts that carry no
   rule of one game: the scope key, the registry of the objects an account sees, the owners' accounts with their
   sums and transfers, the three ways a supply becomes a state (balance, range, sum), the island modifiers and the
   productivity composer. A game's rules (its curves, caps, names) stay in its own files and call these; nothing here
   names a game. account_test.c covers it with a second account kind on session scope. */
#ifndef HLIB_ACCOUNT_LOGIC_H
#define HLIB_ACCOUNT_LOGIC_H

#include <stddef.h>
#include <stdint.h>

/* ---- scope: what an account is kept per; the system picks the kind, the core only compares ---- */

enum { AC_SCOPE_AREA, AC_SCOPE_SESSION, AC_SCOPE_PAIR };
typedef struct {
    uint8_t kind; /* AC_SCOPE_* */
    uint32_t a, b; /* the area id, the session's key, or the two parties of a pair (b 0 otherwise) */
} AcScope;
AcScope ac_scope(int kind, uint32_t a, uint32_t b);
int ac_scope_eq(AcScope x, AcScope y);

/* ---- registry: the objects an account sees, by object id; the facts every account of that scope shares ---- */

typedef struct AcObj {
    long long oid;
    uint32_t owner;
    float x, z;
    float productivity; /* the object's own, 0..n; -1 none */
    uint8_t seen, fresh; /* seen in this pass; first met in it (not from a save) */
    uint8_t off_by_others, off_by_us, want_off; /* paused by someone else; by this system; what the step asks */
} AcObj;

/* A caller-owned array of records that each begin with an AcObj (stride is the record's size): the view the
   functions grow and prune; the caller keeps its own field names for the array, its count and capacity. */
typedef struct {
    void **items;
    int *n, *cap;
    size_t stride;
} AcSlab;
void *ac_obj(const AcSlab *s, long long oid, int create); /* found, or a zeroed record (fresh, productivity -1); NULL without memory or a stride below AcObj */
void ac_obj_begin(const AcSlab *s);                        /* before a pass: nothing is seen */
/* after a pass: the records that were not seen, or that keep(rec) refuses, are gone; 1 when any went */
int ac_obj_prune(const AcSlab *s, int (*keep)(const void *rec));
int ac_obj_active(const AcObj *o); /* paused by no one */

/* ---- accounts: one per owner within a record; the sums of a second and what moved between records ---- */

#define AC_MAX_OWNERS 8
#define AC_MAX_LINKS 8
typedef struct {
    uint32_t owner;
    double produced, consumed, sent, received; /* the sums of this second; sent and received are transfers, never netted */
    int factor;                                /* the shortage factor in percent */
    long long short_since;                     /* game ms a shortage began, -1 none */
    uint8_t news_seen, news_warned;            /* the warning as last told (not saved) */
} AcAccount;

typedef struct {
    uint32_t owner;
    int to, percent; /* the other record's id, the share of the surplus sent */
} AcLink;

/* one record of one account kind and scope: the owners' accounts and the links to other records */
typedef struct AcBook {
    AcAccount acc[AC_MAX_OWNERS];
    int nacc;
    AcLink link[AC_MAX_LINKS];
    double moved[AC_MAX_LINKS]; /* what each link carried at its last turn (not saved; a target without a turn is kept right) */
    int nlink;
} AcBook;

AcAccount *ac_account(AcBook *b, uint32_t owner, int create); /* NULL when absent and not created, or the table is full */
void ac_book_zero_sums(AcBook *b);
double ac_net(const AcAccount *c);                   /* produced + received - sent */
/* the energy bar's fill: (net - draw) / net in percent, 0 when nothing is produced or the draw is not met */
double ac_fill(double net, double consumed);
int ac_warned(const AcAccount *c, int warning_pct);  /* there is demand and the net is under warning_pct of it */
/* the one link's turn (from's record): the share of the owner's whole surplus there; the target takes only the change
   from what the link carried before, so a target that has no turn now stays right */
void ac_link_step(AcBook *from, int link, AcBook *to);
/* a record's turn, after its sums: what the links into it (it has the id to_id) carried at their last turns */
void ac_link_receive(AcBook *to, int to_id, const AcBook *from);
int ac_link_set(AcBook *b, uint32_t owner, int to, int percent); /* percent 0 removes; 0 when nothing changed */

/* ---- supply by balance: net supply against demand ---- */

typedef struct {
    int full_at;       /* supply percent from which nothing is short */
    int floor_at;      /* supply percent at which the factor is at its lowest */
    int low, high;     /* the factor at floor_at and just under full_at */
} AcShortage;
double ac_supply_pct(double net, double demand); /* 100 without demand */
int ac_shortage_factor(double net, double demand, const AcShortage *s);
/* the factor with a cooldown: a drop below 100 shows only once the shortage has lasted cooldown_ms; 1 when it changed */
int ac_account_turn(AcAccount *c, int factor, long long now_ms, int cooldown_ms);
/* the band of a supply percent among ascending edges (n edges, n + 1 bands) */
int ac_band(double pct, const int *edges, int n);

/* ---- supply by range: a value against states as ranges, and the window a gate asks for ---- */

/* ranges[i] = {lo, hi}, state 0 the highest; a value above the top is state 0, under the bottom the last */
int ac_range_index(double v, const int (*ranges)[2], int n);
int ac_range_has(double v, int lo, int hi); /* lo <= v <= hi */
double ac_normalized(double v, double lo, double hi); /* -100 .. 100 across the span, 0 on a flat one */
/* a session's value from its scopes': the sum of their values (the sum held to +-cap) against the sum of their spans
   (lo..hi each, times span_factor), normalised; 0 without scopes or span */
double ac_aggregate(long long sum, int count, int lo, int hi, double span_factor, int cap);

/* ---- supply by sum: buckets that add up, clamped ---- */

double ac_sum(const double *buckets, int n);
int ac_floor_clamp(double v, int lo, int hi); /* floor, then into lo..hi */

/* ---- island modifiers: a flat and a percent change on a bucket, timed or permanent ---- */

#define AC_MAX_MODS 16
typedef struct {
    uint32_t source;   /* who posted it (a withdrawal names it) */
    int bucket;
    double flat, pct;
    long long until_ms; /* 0 permanent */
} AcMod;
typedef struct {
    AcMod m[AC_MAX_MODS];
    int n;
} AcMods;
int ac_mod_post(AcMods *l, uint32_t source, int bucket, double flat, double pct, long long until_ms); /* 0 full */
int ac_mod_withdraw(AcMods *l, uint32_t source);                      /* how many went */
int ac_mod_expire(AcMods *l, long long now_ms);                       /* how many ended */
/* the buckets with the live modifiers added: flat first, then the percent on that bucket's sum */
void ac_mod_apply(const AcMods *l, double *buckets, int n, long long now_ms);

/* ---- the curves, the approach and the overlap every account's rules use ---- */

typedef struct {
    float x, y;
} AcPoint;
double ac_curve(const AcPoint *p, int n, double x); /* a piecewise linear curve, sorted by x; 100 without points */
double ac_approach(double now, double target, double step);
/* the share kept of a circle that overlaps others' circles (the lens areas, in percent, never under floor_pct) */
int ac_overlap(float radius, const float *radii, const float *dist, int n, int floor_pct);

/* ---- the productivity composer: the one writer of a building's productivity step ---- */

/* An account's input is a percent; the composed percent is the base taken as is, times each later input / 100. The
   step is the nearest of the list's buff steps, in units of `unit` percent, between lo and hi. */
typedef struct {
    double pct;
    int inputs;
} AcCompose;
void ac_compose_init(AcCompose *c);                   /* neutral: 100 */
void ac_compose_base(AcCompose *c, double pct);       /* the first input, as it stands */
void ac_compose_mul(AcCompose *c, double pct);        /* every other input */
int ac_step(double pct, int unit, int lo, int hi);    /* percent to the signed step the buff list is keyed by */

#endif
