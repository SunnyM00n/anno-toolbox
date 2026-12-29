/* The live link's sound-bank reloads (livelink_module.h): the request's flight (llr_start_banks, llr_banks_progress) and
   the same reload for a caller of the library (hlib_banks_reload_begin / _poll). Start at llr_start_banks. */
#include "hlib.h"
#include "livelink.h"
#include "livelink_logic.h"
#include "livelink_module.h"
#include "targets.h"
#include "util.h"
#include <stdio.h>
#include <string.h>

#define BANKS_WAIT_MS 10000
/* Sound banks (reload.banks; docs/guides/live-link.md section 9): the language switch's own pattern for one bank - unload it (or
   un-prepare it), then load it again - through Wwise's public calls with our callback, so each step's result is known.
   Whole banks first; a refusal or a failed unload tries the prepared kind. The bank list's record of the id stays. */
typedef void(__cdecl *AkBankCb)(uint32_t id, const void *ptr, int result, void *cookie);
typedef int(__cdecl *AkLoadFn)(uint32_t id, AkBankCb cb, void *cookie, uint32_t type);
typedef int(__cdecl *AkUnloadFn)(uint32_t id, const void *mem, AkBankCb cb, void *cookie, uint32_t type);
typedef int(__cdecl *AkPrepareFn)(int op, uint32_t id, AkBankCb cb, void *cookie, uint32_t flags, uint32_t type);
#define AK_SUCCESS 1

enum { BK_START, BK_UNLOAD_WHOLE, BK_UNLOAD_PREPARED, BK_LOAD, BK_END };
typedef struct {
    LLBankResult res;
    int step;
    volatile LONG seen, code; /* the callback's: set on Wwise's bank thread */
} Bank;
static Bank s_bank[LL_NAMES_MAX];
static int s_nbank;
static volatile LONG s_bank_gen;
/* the words of s_bank belong to one reload at a time: the link's request (held by lnk_fl.kind, on the UI thread) or a caller of
   the library (the time of its begin, 0 when free, until its poll's end or a stale hold). The caller's mark is one atomic
   word taken by compare-exchange; each side takes its mark and then looks at the other's, so at least one of two racing
   starts sees the other. A hold counts as stale after twice the bank wait: a chosen margin [T], not a measured one. */
static volatile LONGLONG s_bank_caller;
#define BANK_HOLD_STALE_MS (2 * BANKS_WAIT_MS)

static void __cdecl bank_cb(uint32_t id, const void *ptr, int result, void *cookie) {
    uintptr_t c = (uintptr_t)cookie;
    unsigned i = (unsigned)(c & 0xff);
    (void)id, (void)ptr;
    if ((LONG)(c >> 8) != s_bank_gen || i >= LL_NAMES_MAX) return; /* the answer to a request that is over */
    InterlockedExchange(&s_bank[i].code, result);
    InterlockedExchange(&s_bank[i].seen, 1);
}

static void *bank_cookie(int i) { return (void *)(((uintptr_t)s_bank_gen << 8) | (uintptr_t)i); }

static void bank_end(Bank *b, int code) { b->res.code = code, b->step = BK_END; }

/* the unload of one kind of bank is asked for; a refusal at once counts as a failed callback */
static void bank_ask_unload(int i, int prepared) {
    Bank *b = &s_bank[i];
    AkUnloadFn unload = (AkUnloadFn)hlib_target(T_AK_UNLOAD_BANK);
    AkPrepareFn prepare = (AkPrepareFn)hlib_target(T_AK_PREPARE_BANK);
    int r;
    InterlockedExchange(&b->seen, 0);
    b->res.prepared = prepared, b->step = prepared ? BK_UNLOAD_PREPARED : BK_UNLOAD_WHOLE;
    r = prepared ? prepare(1, b->res.id, bank_cb, bank_cookie(i), 1, 0) : unload(b->res.id, NULL, bank_cb, bank_cookie(i), 0);
    if (r != AK_SUCCESS) InterlockedExchange(&b->code, r), InterlockedExchange(&b->seen, 1);
}

static void bank_ask_load(int i) {
    Bank *b = &s_bank[i];
    AkLoadFn load = (AkLoadFn)hlib_target(T_AK_LOAD_BANK);
    AkPrepareFn prepare = (AkPrepareFn)hlib_target(T_AK_PREPARE_BANK);
    int r;
    InterlockedExchange(&b->seen, 0);
    b->step = BK_LOAD;
    r = b->res.prepared ? prepare(0, b->res.id, bank_cb, bank_cookie(i), 0, 0) : load(b->res.id, bank_cb, bank_cookie(i), 0);
    if (r != AK_SUCCESS) b->res.ak = r, bank_end(b, LL_BANK_LOAD_FAILED);
}

/* one step of a bank when its callback has come in (or at the start) */
static void bank_step(int i) {
    Bank *b = &s_bank[i];
    if (b->step == BK_START) {
        bank_ask_unload(i, 0);
    } else if (!b->seen) {
        return; /* still waiting for Wwise's bank thread */
    } else if (b->step == BK_UNLOAD_WHOLE) {
        if (b->code == AK_SUCCESS) bank_ask_load(i);
        else b->res.ak = (int)b->code, bank_ask_unload(i, 1); /* not a whole bank: a prepared one, then */
    } else if (b->step == BK_UNLOAD_PREPARED) {
        if (b->code == AK_SUCCESS) bank_ask_load(i);
        else b->res.ak = (int)b->code, bank_end(b, LL_BANK_UNLOAD_FAILED);
    } else if (b->step == BK_LOAD) {
        b->res.ak = (int)b->code;
        bank_end(b, b->code == AK_SUCCESS ? LL_BANK_DONE : LL_BANK_LOAD_FAILED);
    }
}

void llr_banks_progress(ULONGLONG now) {
    static char json[LNK_JSON_MAX];
    LLBankResult res[LL_NAMES_MAX];
    const char *why = "";
    int open = 0;
    for (int i = 0; i < s_nbank; i++) {
        if (s_bank[i].step != BK_END) bank_step(i);
        open += s_bank[i].step != BK_END;
    }
    if (open && ll_waited_out(lnk_fl.started, now, BANKS_WAIT_MS)) {
        for (int i = 0; i < s_nbank; i++)
            if (s_bank[i].step != BK_END) bank_end(&s_bank[i], LL_BANK_TIMEOUT); /* no callback: Wwise's bank thread is busy */
        open = 0;
    }
    if (open) return;
    for (int i = 0; i < s_nbank; i++) res[i] = s_bank[i].res;
    ll_banks_json(json, sizeof json, res, s_nbank);
    lnk_answer(ll_banks_status(res, s_nbank, &why), why, json);
}

void llr_start_banks(const LLRequest *r, ULONGLONG now) {
    void **engine = (void **)hlib_target(T_DATA_SOUND_ENGINE);
    if (!engine || !*engine || !*((unsigned char *)*engine + T_OFF_SOUND_READY)) {
        lnk_answer("unavailable", "the sound engine is not up (no audio device, or the game is still starting)", NULL);
        return;
    }
    if (r->nnames <= 0) {
        lnk_answer("skipped", "no bank named", NULL);
        return;
    }
    lnk_fl.kind = FL_BANKS, lnk_fl.started = now; /* the link's mark first, then the caller's is looked at */
    MemoryBarrier();
    LONGLONG held = InterlockedCompareExchange64(&s_bank_caller, 0, 0);
    if (ll_hold_active(held != 0, (uint64_t)held, now, BANK_HOLD_STALE_MS)) {
        lnk_fl.kind = FL_NONE;
        lnk_answer("refused", "a bank reload of the library's own caller is running", NULL);
        return;
    }
    memset(s_bank, 0, sizeof s_bank);
    InterlockedIncrement(&s_bank_gen);
    s_nbank = r->nnames;
    for (int i = 0; i < r->nnames; i++) {
        snprintf(s_bank[i].res.name, LL_NAME_LEN, "%s", r->names[i]);
        s_bank[i].res.id = hlib_wwise_id(r->names[i]);
        if (s_bank[i].res.id == LL_BANK_INIT_ID) bank_end(&s_bank[i], LL_BANK_PROTECTED); /* the Init bank carries every bus */
    }
    hlib_logf("live link: banks: %d bank(s) are unloaded and loaded again", s_nbank);
    llr_banks_progress(now);
}

/* The same bank reload for a caller of the library (the warm switch), without the request flight; the bank words
   (s_bank) are the request's, so it is refused while the link's own request holds them. 1 begun, 0 refused (why says) */
int hlib_banks_reload_begin(const char *const *names, int count, char *why, int cap) {
    void **engine = (void **)hlib_target(T_DATA_SOUND_ENGINE);
    if (cap > 0) why[0] = 0;
    ULONGLONG at = GetTickCount64();
    if (lnk_fl.kind == FL_BANKS) return snprintf(why, (size_t)cap, "a bank reload of the link runs"), 0;
    LONGLONG held = InterlockedCompareExchange64(&s_bank_caller, 0, 0);
    if (ll_hold_active(held != 0, (uint64_t)held, at, BANK_HOLD_STALE_MS)) return snprintf(why, (size_t)cap, "a bank reload of a caller runs"), 0;
    if (InterlockedCompareExchange64(&s_bank_caller, (LONGLONG)at, held) != held) /* a stale hold is taken over, a free one taken */
        return snprintf(why, (size_t)cap, "a bank reload of a caller runs"), 0;
    MemoryBarrier();
    if (lnk_fl.kind == FL_BANKS) { /* the link's request got in between */
        InterlockedExchange64(&s_bank_caller, 0);
        return snprintf(why, (size_t)cap, "a bank reload of the link runs"), 0;
    }
    if (!engine || !*engine || !*((unsigned char *)*engine + T_OFF_SOUND_READY))
        return InterlockedExchange64(&s_bank_caller, 0), snprintf(why, (size_t)cap, "the sound engine is not up"), 0;
    if (count <= 0) return InterlockedExchange64(&s_bank_caller, 0), snprintf(why, (size_t)cap, "no bank named"), 0;
    if (count > LL_NAMES_MAX) return InterlockedExchange64(&s_bank_caller, 0), snprintf(why, (size_t)cap, "more than %d banks", LL_NAMES_MAX), 0;
    memset(s_bank, 0, sizeof s_bank);
    InterlockedIncrement(&s_bank_gen);
    s_nbank = count;
    for (int i = 0; i < count; i++) {
        snprintf(s_bank[i].res.name, LL_NAME_LEN, "%s", names[i]);
        s_bank[i].res.id = hlib_wwise_id(names[i]);
        if (s_bank[i].res.id == LL_BANK_INIT_ID) bank_end(&s_bank[i], LL_BANK_PROTECTED);
    }
    hlib_logf("bank reload: %d bank(s) are unloaded and loaded again", count);
    return 1;
}

/* Steps the banks; 1 when every one ended (*bad: those that did not load again, why the first's words), 0 while one is open.
   started is the begin's time: the link's own wait limit applies. */
int hlib_banks_reload_poll(unsigned long long started, unsigned long long now, int *bad, char *why, int cap) {
    int open = 0;
    for (int i = 0; i < s_nbank; i++) {
        if (s_bank[i].step != BK_END) bank_step(i);
        open += s_bank[i].step != BK_END;
    }
    if (open && ll_waited_out(started, now, BANKS_WAIT_MS)) {
        for (int i = 0; i < s_nbank; i++)
            if (s_bank[i].step != BK_END) bank_end(&s_bank[i], LL_BANK_TIMEOUT);
        open = 0;
    }
    if (open) return 0;
    *bad = 0;
    if (cap > 0) why[0] = 0;
    for (int i = 0; i < s_nbank; i++)
        if (s_bank[i].res.code != LL_BANK_DONE && !(*bad)++ && cap > 0) snprintf(why, (size_t)cap, "bank %s: code %d", s_bank[i].res.name, s_bank[i].res.code);
    InterlockedExchange64(&s_bank_caller, 0); /* the words are free again */
    return 1;
}
