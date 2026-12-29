/* Host test of the live check's counting (layercount_logic.c): a built stub counts and goes on to the real function, the
   verdict on a placed jump, and the layer report as JSON. */
#include "hosttest.h"
#include "layercount_logic.h"
#include <stdlib.h>
#include <string.h>
#include <windows.h>

static int plus_one(int x) { return x + 1; }

static void stub_counts_and_goes_on(void) {
    /* the pool's split: the stubs' page executable and read-only, the counters' page writable and never executable */
    unsigned char *page = (unsigned char *)VirtualAlloc(NULL, 8192, MEM_RESERVE, PAGE_NOACCESS);
    CHECK(page != NULL);
    if (!page) return;
    CHECK(VirtualAlloc(page, 4096, MEM_COMMIT, PAGE_EXECUTE_READ) && VirtualAlloc(page + 4096, 4096, MEM_COMMIT, PAGE_READWRITE));
    volatile long long *counter = (volatile long long *)(page + 4096);
    DWORD old;
    CHECK(VirtualProtect(page, 4096, PAGE_EXECUTE_READWRITE, &old)); /* written the way layer.c writes: raised, then back */
    CHECK(lcnt_stub(page, (const void *)counter, (const void *)&plus_one));
    CHECK(VirtualProtect(page, 4096, PAGE_EXECUTE_READ, &old));
    int (*call)(int) = (int (*)(int))(void *)page;
    CHECK(call(41) == 42 && *counter == 1);
    CHECK(call(1) == 2 && call(2) == 3 && *counter == 3);
    /* a counter more than 2 GB away cannot be reached by the stub: refused, nothing half written */
    unsigned char stub[LCNT_STUB_BYTES];
    memset(stub, 0x90, sizeof(stub));
    CHECK(!lcnt_stub(stub, stub + 0x90000000ll, &plus_one) && stub[0] == 0x90);
    VirtualFree(page, 0, MEM_RELEASE);
}
static void jump_verdicts(void) {
    unsigned char site[16] = {0xFF, 0x25, 0, 0, 0, 0};
    const void *mine = (const void *)0x1122334455667788ull;
    const void *other = (const void *)0x0000000140001000ull;
    uint64_t landing = 1;
    memcpy(site + 6, &mine, sizeof(mine));
    CHECK(lcnt_judge_jump(site, sizeof(site), mine, &landing) == LCNT_OURS && landing == 0);
    CHECK(lcnt_judge_jump(site, sizeof(site), other, &landing) == LCNT_TAKEN && landing == 0x1122334455667788ull);
    site[0] = 0xE9; /* a relative jump: not our form */
    CHECK(lcnt_judge_jump(site, sizeof(site), mine, &landing) == LCNT_CHANGED && landing == 0);
    CHECK(lcnt_judge_jump(site, 5, mine, NULL) == LCNT_CHANGED && lcnt_judge_jump(NULL, 16, mine, NULL) == LCNT_CHANGED);
    CHECK(!strcmp(lcnt_state_name(LCNT_TAKEN), "taken over") && !strcmp(lcnt_state_name(99), "?"));
}

static int g_allocs, g_fail_at;
static void *flaky(void *p, size_t n) {
    return ++g_allocs == g_fail_at ? NULL : realloc(p, n);
}

static void report_text(void) {
    LcntRow rows[2];
    memset(rows, 0, sizeof(rows));
    rows[0].owner = "mods", rows[0].target = "T_AREA_TICK", rows[0].how = "layer", rows[0].kind = "before";
    rows[0].state = LCNT_OURS, rows[0].is_counted = 1, rows[0].is_first = 1, rows[0].entered = 12, rows[0].forwarded = 12;
    rows[1].owner = "a\"b\x01", rows[1].target = "T_X", rows[1].how = "jump", rows[1].kind = "replaces";
    rows[1].state = LCNT_TAKEN, rows[1].landing = 0xABCDull;
    uint64_t hits[3] = {0, 7, 0}, points[2] = {5, 0};
    const char *names[3] = {"T_A", "T_B", "T_C"}, *point_names[2] = {"ui frame", "game step"};
    LcntCounts counts = {hits, names, 3, points, point_names, 2};
    LcntHeader h = {"anno117", "started", 4242, 1500};
    size_t len = 0;
    char *text = lcnt_report(&h, rows, 2, &counts, &len);
    CHECK(text && len == strlen(text));
    if (text) {
        CHECK(strstr(text, "\"mode\":\"live\"") && strstr(text, "\"milestone\":\"started\"") && strstr(text, "\"pid\":4242"));
        CHECK(strstr(text, "\"entered\":12,\"forwarded\":12"));
        CHECK(strstr(text, "\"owner\":\"a\\\"b\\u0001\"") && strstr(text, "\"state\":\"taken over\",\"landing\":\"0xABCD\""));
        CHECK(strstr(text, "\"hits\":{\"T_B\":7}") && !strstr(text, "T_A\":"));
        CHECK(strstr(text, "\"points\":{\"ui frame\":5}") && !strstr(text, "game step"));
        CHECK(strstr(text, "T_X\",\"how\":\"jump\"") && !strstr(strstr(text, "T_X"), "entered"));
    }
    free(text);
    char *none = lcnt_report(&h, rows, 0, &(LcntCounts){hits, names, 0, points, point_names, 0}, NULL);
    CHECK(none && strstr(none, "\"layers\":[],\"hits\":{},\"points\":{}}"));
    free(none);
    /* an allocation that fails anywhere gives NULL, never a half report; the allocator works again afterwards */
    lcnt_set_realloc(flaky);
    for (g_fail_at = 1; g_fail_at <= 12; g_fail_at++) {
        g_allocs = 0;
        char *broken = lcnt_report(&h, rows, 2, &counts, &len);
        CHECK(broken == NULL || g_allocs < g_fail_at);
        free(broken);
    }
    g_fail_at = 0;
    lcnt_set_realloc(NULL);
    char *again = lcnt_report(&h, rows, 2, &counts, &len);
    CHECK(again != NULL);
    free(again);}

int main(void) {
    stub_counts_and_goes_on();
    jump_verdicts();
    report_text();
    HOSTTEST_END("layercount_test");
}
