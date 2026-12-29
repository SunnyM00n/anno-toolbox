/* Host test of the save chunks' raw keep (persist_logic.c): the routes with the switch off and on, the store of kept
   blocks, and a save read and written again through fake streams: an inactive module's block comes back byte for
   byte, an active module reads and writes its own. build.cmd test. */
#include "persist_logic.h"
#include <stdio.h>
#include <string.h>
#include "hosttest.h"

static void test_routes(void) {
    /* off: as before, whatever the gate says */
    CHECK(psl_route(0, 1, 0) == PSL_ROUTE_MODULE && psl_route(0, 1, 1) == PSL_ROUTE_MODULE);
    CHECK(psl_route(0, 0, 0) == PSL_ROUTE_NONE && psl_route(0, 0, 1) == PSL_ROUTE_NONE);
    CHECK(psl_route(1, 1, 1) == PSL_ROUTE_MODULE);
    CHECK(psl_route(1, 1, 0) == PSL_ROUTE_KEEP);
    CHECK(psl_route(1, 0, 0) == PSL_ROUTE_KEEP); /* its module never installed (off in the ini) */
    CHECK(psl_route(1, 0, 1) == PSL_ROUTE_NONE); /* an active module that did not register it: no reader, as before */
}

/* no guard needed: as before; needed with a verdict: the chunks load; needed without one (the hook did not install, or
   stopped after a fault): every chunk loads as absent */
static void test_guard(void) {
    CHECK(!psl_load_unguarded(0, 0, 5) && !psl_load_unguarded(0, 5, 5));
    CHECK(!psl_load_unguarded(1, 5, 5)); /* the verdict of this load */
    CHECK(psl_load_unguarded(1, 0, 5));  /* none given */
    /* two loads in a row, the second without a meta read: the first's verdict (generation 5) does not cover generation 6 */
    CHECK(!psl_load_unguarded(1, 5, 5) && psl_load_unguarded(1, 5, 6));
    CHECK(psl_load_unguarded(1, 5, 7)); /* nor after a game's end */
    /* a save needs no verdict of its own (the meta part is written after the chunks): only the check running. A new game's
       first save, with no meta event since the game's end, writes its chunks; a dead or absent check writes none; a mode
       that needs no guard writes as always. A load still needs its generation's verdict. */
    CHECK(!psl_save_unguarded(1, 1));
    CHECK(psl_save_unguarded(1, 0) && !psl_save_unguarded(0, 0) && !psl_save_unguarded(0, 1));
    CHECK(!psl_save_unguarded(1, 1) && psl_load_unguarded(1, 0, 8)); /* the same state: the save writes, the load has no verdict */
    /* the notice: from the moment the check is down, not only after a loss; none while it runs or is not needed */
    CHECK(psl_guard_notice(1, 0, 0) && psl_guard_notice(1, 0, 1) && psl_guard_notice(0, 1, 1));
    CHECK(!psl_guard_notice(1, 1, 0) && !psl_guard_notice(0, 0, 0) && !psl_guard_notice(0, 1, 0));
}

static void test_store(void) {
    PslStore s = {0};
    int a, b;
    const unsigned char one[3] = {1, 2, 3}, two[2] = {9, 8};
    CHECK(psl_keep(&s, "trees", &a, one, 3) && s.count == 1 && s.total_bytes == 3);
    CHECK(psl_keep(&s, "trees", &b, two, 2) && s.count == 2); /* another session: its own copy */
    CHECK(psl_keep(&s, "trees", &a, two, 2) && s.count == 2 && s.total_bytes == 4); /* replaced */
    const PslKept *k = psl_kept(&s, "trees", &a);
    CHECK(k && k->size == 2 && !memcmp(k->bytes, two, 2));
    CHECK(!psl_kept(&s, "fleet", &a));
    CHECK(psl_keep(&s, "empty", &a, NULL, 0) && psl_kept(&s, "empty", &a)->size == 0);
    /* over the cap: refused, and the older copy goes too, so a stale one is never written back */
    CHECK(!psl_keep(&s, "trees", &a, one, PSL_KEEP_MAX_BYTES + 1u) && !psl_kept(&s, "trees", &a));
    CHECK(psl_forget_session(&s, &a) == 1 && s.count == 1 && psl_kept(&s, "trees", &b));
    CHECK(psl_forget_session(&s, &a) == 0);
    psl_clear(&s);
    CHECK(s.count == 0 && s.total_bytes == 0 && !s.rows && !psl_kept(&s, "trees", &b));
}

/* A fake stream: named attributes, as the engine's serializer holds them. */
#define F_MAX 8
typedef struct {
    const char *name[F_MAX];
    unsigned char bytes[F_MAX][32];
    uint32_t size[F_MAX];
    int n;
} FakeStream;

static void fs_put(FakeStream *f, const char *name, const void *bytes, uint32_t size) {
    f->name[f->n] = name;
    memcpy(f->bytes[f->n], bytes, size);
    f->size[f->n++] = size;
}
static int fs_at(const FakeStream *f, const char *name) {
    for (int i = 0; i < f->n; i++)
        if (!strcmp(f->name[i], name)) return i;
    return -1;
}

/* The modules: a gate per module index, each one's state as its load read it, the locks counted. */
typedef struct {
    FakeStream *in, *out;
    const PslChunk *chunks;
    int open[4];
    int close_on_load; /* a module whose own load faults: its gate closes there */
    unsigned char loaded[8][32];
    uint32_t loaded_size[8];
    int loads[8], saves[8], locks, unlocks;
} Fake;

static int f_open(void *ctx, int m) {
    Fake *f = (Fake *)ctx;
    return m == -1 || (m >= 0 && m < 4 && f->open[m]);
}
static int f_find(void *ctx, const char *chunk, const unsigned char **bytes, uint32_t *size) {
    Fake *f = (Fake *)ctx;
    int i = fs_at(f->in, chunk);
    if (i < 0) return 0;
    *bytes = f->in->bytes[i];
    *size = f->in->size[i];
    return 1;
}
static int f_write(void *ctx, const char *chunk, const unsigned char *bytes, uint32_t size) {
    fs_put(((Fake *)ctx)->out, chunk, bytes, size);
    return 1;
}
static void f_load(void *ctx, int i) {
    Fake *f = (Fake *)ctx;
    const unsigned char *bytes;
    uint32_t size;
    f->loads[i]++;
    if (f_find(ctx, f->chunks[i].chunk, &bytes, &size)) {
        memcpy(f->loaded[i], bytes, size);
        f->loaded_size[i] = size;
    }
    int m = f->chunks[i].modules[0];
    if (m >= 0 && m < 4 && f->close_on_load == m + 1) f->open[m] = 0;
}
static void f_save(void *ctx, int i) {
    Fake *f = (Fake *)ctx;
    unsigned char own[2] = {0x5a, (unsigned char)i};
    f->saves[i]++;
    fs_put(f->out, f->chunks[i].chunk, own, 2); /* the module's state as it is now */
}
static void f_lock(void *ctx, int exclusive) {
    (void)exclusive;
    ((Fake *)ctx)->locks++;
}
static void f_unlock(void *ctx, int exclusive) {
    (void)exclusive;
    ((Fake *)ctx)->unlocks++;
}

/* 0 trees: registered, its module (0) not active; 1 fleet: registered, active (1); 2 godmode: in the owner table only,
   its module (2) never installed; 3 energyeco: table only, one owner active; 4 licences: table only, its owner
   unknown to the build; 5 Config: the framework's */
static const PslChunk k_chunks[6] = {
    {"trees", {0, PSL_NO_MODULE}, 1},          {"fleet", {1, PSL_NO_MODULE}, 1},
    {"godmode", {2, PSL_NO_MODULE}, 0},        {"energyeco", {3, 1}, 0},
    {"licences", {PSL_NO_MODULE, PSL_NO_MODULE}, 0}, {"Config", {-1, PSL_NO_MODULE}, 1},
};

static void save_in(FakeStream *in) {
    /* the trees block is a whole attribute with a magic, a version and bytes past its length: kept as it is */
    const unsigned char trees[20] = {0x41, 0x32, 0x43, 0x4b, 3, 0, 0, 0, 4, 0, 0, 0, 1, 2, 3, 4, 0xee, 0xee, 0xee, 0xee};
    const unsigned char fleet[5] = {7, 7, 7, 7, 7}, god[3] = {2, 0, 1}, joined[4] = {6, 6, 6, 6}, config[2] = {1, 1};
    memset(in, 0, sizeof(*in));
    fs_put(in, "trees", trees, sizeof(trees));
    fs_put(in, "fleet", fleet, sizeof(fleet));
    fs_put(in, "godmode", god, sizeof(god));
    fs_put(in, "energyeco", joined, sizeof(joined));
    fs_put(in, "Config", config, sizeof(config));
}

static int same_block(const FakeStream *a, const FakeStream *b, const char *name) {
    int i = fs_at(a, name), j = fs_at(b, name);
    return i >= 0 && j >= 0 && a->size[i] == b->size[j] && !memcmp(a->bytes[i], b->bytes[j], a->size[i]);
}

static void test_round_trip(void) {
    static FakeStream in, out;
    PslStore s = {0};
    PslCounts k;
    int session;
    Fake f = {&in, &out, k_chunks, {0, 1, 0, 0}, 0};
    const PslOps ops = {&f, f_open, f_find, f_write, f_load, f_save, f_lock, f_unlock};
    save_in(&in);
    memset(&out, 0, sizeof(out));
    psl_load_pass(&s, &ops, k_chunks, 6, &session, &k);
    /* the active module and the framework read their own; nothing else is called */
    CHECK(f.loads[1] == 1 && f.loaded_size[1] == 5 && f.loaded[1][0] == 7 && f.loads[5] == 1);
    CHECK(f.loads[0] == 0 && f.loads[2] == 0 && f.loads[3] == 0 && f.loads[4] == 0);
    CHECK(k.module_calls == 2 && k.kept == 2 && k.refused == 0 && k.bytes == 23 && !strcmp(k.first, "trees"));
    CHECK(psl_kept(&s, "trees", &session) && psl_kept(&s, "godmode", &session));
    /* energyeco: an owner is active, so no reader (as before); licences: the save has none */
    CHECK(!psl_kept(&s, "energyeco", &session) && !psl_kept(&s, "licences", &session));
    psl_save_pass(&s, &ops, k_chunks, 6, &session, &k);
    CHECK(same_block(&in, &out, "trees") && same_block(&in, &out, "godmode")); /* byte for byte */
    CHECK(f.saves[1] == 1 && f.saves[5] == 1 && f.saves[0] == 0 && f.saves[2] == 0);
    int fleet = fs_at(&out, "fleet");
    CHECK(fleet >= 0 && out.size[fleet] == 2 && out.bytes[fleet][0] == 0x5a); /* its own state, not the old block */
    CHECK(fs_at(&out, "energyeco") < 0 && fs_at(&out, "licences") < 0); /* as before */
    CHECK(k.written == 2 && k.module_calls == 2 && out.n == 4);
    CHECK(f.locks == f.unlocks && f.locks == 5); /* two keeps, three write-back looks (licences finds none) */
    /* a second save of the same session writes the same blocks again */
    memset(&out, 0, sizeof(out));
    psl_save_pass(&s, &ops, k_chunks, 6, &session, &k);
    CHECK(same_block(&in, &out, "trees") && k.written == 2);
    /* another session has none kept: nothing written for the inactive modules */
    memset(&out, 0, sizeof(out));
    psl_save_pass(&s, &ops, k_chunks, 6, &f, &k);
    CHECK(k.written == 0 && fs_at(&out, "trees") < 0 && fs_at(&out, "fleet") >= 0);
    psl_clear(&s);
}

/* a module whose own load closes its gate (a fault, a block too new): its block goes back as it came */
static void test_fault_in_load(void) {
    static FakeStream in, out;
    PslStore s = {0};
    PslCounts k;
    int session;
    Fake f = {&in, &out, k_chunks, {0, 1, 0, 0}, 2}; /* module 1 (fleet) faults in its load */
    const PslOps ops = {&f, f_open, f_find, f_write, f_load, f_save, 0, 0};
    save_in(&in);
    memset(&out, 0, sizeof(out));
    psl_load_pass(&s, &ops, k_chunks, 6, &session, &k);
    CHECK(f.loads[1] == 1 && !f.open[1] && psl_kept(&s, "fleet", &session));
    /* energyeco's one active owner is that module: none of its owners is active now, so it is kept too */
    CHECK(psl_kept(&s, "energyeco", &session) && k.kept == 4 && k.module_calls == 2);
    psl_save_pass(&s, &ops, k_chunks, 6, &session, &k);
    CHECK(same_block(&in, &out, "fleet") && same_block(&in, &out, "energyeco") && f.saves[1] == 0);
    CHECK(k.written == 4 && k.module_calls == 1);
    psl_clear(&s);
}

/* the block's name in a save: the branch's prefix and the chunk, byte for byte as saves hold it */
static void test_block_name(void) {
    char name[PSL_BLOCK_CAP], longest[80];
    psl_block_name(name, "SMPLE.", "trees");
    CHECK(!strcmp(name, "SMPLE.trees"));
    psl_block_name(name, "A1800.", "trees");
    CHECK(!strcmp(name, "A1800.trees"));
    memset(longest, 'x', sizeof(longest) - 1);
    longest[sizeof(longest) - 1] = 0;
    psl_block_name(name, "SMPLE.", longest);
    CHECK(strlen(name) == 62 && !strncmp(name, "SMPLE.x", 7)); /* cut where the saves written so far were cut */
}

/* a game-wide chunk: every session of a save calls the load with its own block; the first call of a load generation takes
   its block (or none), a later call only a newer one, an absent one never; a new generation chooses afresh */
static void test_global_take(void) {
    PslGlobal g = {0, 0};
    int first = -1;
    CHECK(psl_global_take(&g, 1, 100, &first) == 1 && first == 1);  /* the first session's block */
    CHECK(psl_global_take(&g, 1, 90, &first) == 0 && first == 0);   /* an older one is passed over */
    CHECK(psl_global_take(&g, 1, -1, &first) == 0 && first == 0);   /* an absent one never takes */
    CHECK(psl_global_take(&g, 1, 100, &first) == 0 && first == 0);  /* the same stamp is not newer */
    CHECK(psl_global_take(&g, 1, 250, &first) == 1 && first == 0);  /* a newer block wins */
    CHECK(psl_global_take(&g, 1, 0, &first) == 0);                  /* a block of a build without stamps is the oldest */
    CHECK(psl_global_take(&g, 2, -1, &first) == 1 && first == 1);   /* the next load: the first call has no block, so it is told to reset */
    CHECK(psl_global_take(&g, 2, 0, &first) == 1 && first == 0);    /* a stamp-less block beats an absent one */
    CHECK(psl_global_take(&g, 3, 7, &first) == 1 && first == 1 && g.best == 7); /* nothing of load 2 stays */
}

/* a savegame's generation lasts until any game's end moves the load generation on: the next new game is no savegame */
static void test_savegame_gen(void) {
    CHECK(psl_savegame_gen(1, 0) == 0);  /* nothing read yet */
    CHECK(psl_savegame_gen(5, 5) == 5);  /* the marker's read began generation 5 */
    CHECK(psl_savegame_gen(6, 5) == 0);  /* a game's end (generation 6): a new game is not a savegame load */
    CHECK(psl_savegame_gen(7, 7) == 7);  /* the next save marker's read */
}

int main(void) {
    test_savegame_gen();
    test_global_take();
    test_block_name();
    test_routes();
    test_guard();
    test_store();
    test_round_trip();
    test_fault_in_load();
    HOSTTEST_END("persist_test");
}
