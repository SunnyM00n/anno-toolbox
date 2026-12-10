/* Host test of the live widget tree's shared parts: the child step (widgetread.c, the engine stubbed) and the texts
   (widgetread_logic.c): a text as a JSON string with its escapes
   and the replacement of broken UTF-8, inside the room WT_JSON_ROOM asks for. The GUID text: livevalues_test.c. */
#include "targets.h"
#include "widgetread.h"
#include "widgetread_logic.h"
#include "hosttest.h"

#include <stdio.h>
#include <string.h>

/* the k bytes at s written, the length returned checked, nothing past the room or past the NUL */
static int writes(const char *s, size_t k, const char *want) {
    char out[256];
    memset(out, '#', sizeof(out));
    size_t n = wt_json_string(out, s, k);
    return n == strlen(want) && !strcmp(out, want) && n < WT_JSON_ROOM(k) && out[WT_JSON_ROOM(k)] == '#';
}
#define WRITES(s, want) writes(s, sizeof(s) - 1, want)

/* the engine side's stubs: only the child step runs here, over vtables this test lays out */
static void *const *s_image_vt; /* the one table that counts as inside the game's image */
unsigned char *hlib_image_base(void) { return NULL; }
int hlib_in_image(const void *p) { return p == (const void *)s_image_vt; }
void *hlib_target(int id) { return (void)id, (void *)0; }
void hlib_logf(const char *fmt, ...) { (void)fmt; }
void hlib_log_n(int *counter, int cap, const char *fmt, ...) { (void)counter, (void)cap, (void)fmt; }
int hlib_fault_filter(unsigned long code) { return (void)code, 1; }

static uint64_t s_child[2];
static void *s_answer;
static void *child_of(const void *slot) { return (void)slot, s_answer; }

/* one entry of a child list: the widget its accessor answers, nothing for a slot that is none */
static void test_child(void) {
    static void *vt[T_VT_RT_CHILD + 1], *foreign[T_VT_RT_CHILD + 1];
    void **slot[1] = {vt}, **other[1] = {foreign};
    vt[T_VT_RT_CHILD] = (void *)child_of;
    s_image_vt = vt;
    s_answer = s_child;
    CHECK(wr_child(slot) == s_child);
    CHECK(!wr_child(NULL) && !wr_child((char *)slot + 1)); /* no slot, a misaligned one */
    CHECK(!wr_child(other));                               /* a table outside the image: never called */
    s_answer = (char *)s_child + 1;
    CHECK(!wr_child(slot));
    s_answer = NULL;
    CHECK(!wr_child(slot));
}

static int s_reads;
static int *faulting_reader(const void *rec, int *status, void *props, void *var, char flag) {
    (void)rec, (void)props, (void)var, (void)flag;
    s_reads++;
    *(volatile int *)0 = 1;
    return status;
}

static int take_nothing(void *out, const unsigned char *var) { return (void)out, (void)var, 1; }

/* a built-in reader that faults is never called again, also by a later walk */
static void test_a_fault_ends_the_readers(void) {
    static void *vt[T_VT_PROP_READ + 1];
    static unsigned char rec[T_OFF_PROP_NAME + 64];
    static const char *name = "Text";
    void *table = vt;
    CRITICAL_SECTION cs;
    InitializeCriticalSection(&cs);
    vt[T_VT_PROP_READ] = (void *)faulting_reader;
    memcpy(rec, &table, sizeof table);
    memcpy(rec + T_OFF_PROP_NAME, &name, sizeof name);
    WrProps first = {&cs, NULL, 1, 0, "test"}, later = {&cs, NULL, 1, 0, "test"};
    CHECK(!wr_read_property(&first, rec, NULL, take_nothing, NULL) && s_reads == 1 && !first.getters && first.faults == 1);
    CHECK(!wr_read_property(&later, rec, NULL, take_nothing, NULL) && s_reads == 1 && !later.getters);
    DeleteCriticalSection(&cs);
}

static CRITICAL_SECTION s_scene;
static HANDLE s_held, s_release;
static DWORD WINAPI holder(void *unused) {
    (void)unused;
    EnterCriticalSection(&s_scene);
    SetEvent(s_held);
    WaitForSingleObject(s_release, 10000);
    LeaveCriticalSection(&s_scene);
    return 0;
}

static void count_walk(void *ctx) { ++*(int *)ctx; }

/* the scene's lock is tried, never waited for */
static void test_a_taken_lock_is_not_waited_for(void) {
    int walks = 0;
    InitializeCriticalSection(&s_scene);
    s_held = CreateEventA(NULL, TRUE, FALSE, NULL), s_release = CreateEventA(NULL, TRUE, FALSE, NULL);
    HANDLE other = CreateThread(NULL, 0, holder, NULL, 0, NULL);
    CHECK(WaitForSingleObject(s_held, 5000) == WAIT_OBJECT_0);
    ULONGLONG before = GetTickCount64();
    CHECK(!wr_walk_locked(&s_scene, count_walk, &walks) && !walks && GetTickCount64() - before < 1000);
    SetEvent(s_release);
    WaitForSingleObject(other, 5000);
    CHECK(wr_walk_locked(&s_scene, count_walk, &walks) && walks == 1);
    CHECK(s_scene.RecursionCount == 0); /* given back */
    CloseHandle(other), CloseHandle(s_held), CloseHandle(s_release);
    DeleteCriticalSection(&s_scene);
}

int main(void) {
    test_child();
    test_a_fault_ends_the_readers();
    test_a_taken_lock_is_not_waited_for();
    CHECK(WRITES("", "\"\""));
    CHECK(WRITES("plain text", "\"plain text\""));
    CHECK(WRITES("a\"b\\c/d", "\"a\\\"b\\\\c/d\""));
    CHECK(WRITES("\n\t\x01\x1f", "\"\\u000a\\u0009\\u0001\\u001f\""));
    CHECK(WRITES("a\0b", "\"a\\u0000b\"")); /* the length is the caller's, not the first NUL */
    CHECK(WRITES("\x7f", "\"\x7f\""));
    /* two, three and four byte sequences stay as they are */
    CHECK(WRITES("\xc3\xa9\xe2\x82\xac\xf0\x9f\x98\x80", "\"\xc3\xa9\xe2\x82\xac\xf0\x9f\x98\x80\""));
    /* stray continuation, overlong lead, bad lead */
    CHECK(WRITES("\x80", "\"\\ufffd\""));
    CHECK(WRITES("\xc0\xaf", "\"\\ufffd\\ufffd\""));
    CHECK(WRITES("\xf5x", "\"\\ufffdx\""));
    /* cut at the end, a follower that is none */
    CHECK(WRITES("\xe2\x82", "\"\\ufffd\\ufffd\""));
    CHECK(WRITES("\xc3x", "\"\\ufffdx\""));
    CHECK(writes("\xc3\xa9", 1, "\"\\ufffd\""));
    /* overlong three and four byte forms, a surrogate, past U+10FFFF */
    CHECK(WRITES("\xe0\x80\x80", "\"\\ufffd\\ufffd\\ufffd\""));
    CHECK(WRITES("\xed\xa0\x80", "\"\\ufffd\\ufffd\\ufffd\""));
    CHECK(WRITES("\xf0\x80\x80\x80", "\"\\ufffd\\ufffd\\ufffd\\ufffd\""));
    CHECK(WRITES("\xf4\x90\x80\x80", "\"\\ufffd\\ufffd\\ufffd\\ufffd\""));
    CHECK(WRITES("\x01\x01\x01\x01", "\"\\u0001\\u0001\\u0001\\u0001\"")); /* the longest a text can grow */
    HOSTTEST_END("widgetread_test");
}
