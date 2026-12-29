/* Host test of the mods index: its pure parts (mods_logic.c: the walk's rules, the index table built anew and freed,
   the branch's data place read from a branch record) and its engine side (mods.c, the engine stubbed: the index
   built again on its own thread while readers read). build.cmd test. */
#include "faultfilter_logic.h"
#include "framework.h"
#include "mods_logic.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "hosttest.h"

static int g_freed;
static volatile LONG g_invalidated;
static char g_root[MAX_PATH]; /* the stand-in Documents folder of the game */

static void test_names(void) {
    CHECK(mds_name_matches("Assets.XML", "assets.xml"));
    CHECK(!mds_name_matches("assets.xml.bak", "assets.xml"));
    CHECK(mds_name_matches("x.trees.json", "*.trees.json"));
    CHECK(mds_name_matches(".JSON", "*.json"));
    CHECK(!mds_name_matches("json", "*.json"));
    CHECK(mds_is_indexed("assets.xml") && mds_is_indexed("sample-index.json") && !mds_is_indexed("a.xml"));
    /* the walk: "." names never, a "-" mod folder only below the top, folders down to MDS_MAX_DEPTH */
    CHECK(!mds_walk_enters(".git", 3, 1) && !mds_walk_enters(".x.json", 0, 0));
    CHECK(!mds_walk_enters("-off", 0, 1) && mds_walk_enters("-off", 1, 1) && !mds_walk_enters("-a.json", 0, 0));
    CHECK(mds_walk_enters("data", MDS_MAX_DEPTH - 1, 1) && !mds_walk_enters("data", MDS_MAX_DEPTH, 1));
    CHECK(mds_walk_enters("a.json", MDS_MAX_DEPTH + 5, 0)); /* a file at the bottom is still read */
}

#define MAIN_DOCUMENT "main.json" /* the stand-in edition's main document */
static const HlibEdition g_edition = {.name = "test", .main_document = MAIN_DOCUMENT};
const HlibEdition *hlib_edition(void) { return &g_edition; }

static void free_text(char *t) {
    g_freed++;
    free(t);
}

static void test_index(void) {
    MdsIndex x = {0};
    MdsFile *f = mds_index_add(&x, "C:\\m\\a\\assets.xml", 7);
    CHECK(f && 0 == strcmp(f->name, "assets.xml"));
    f->text = (char *)malloc(4);
    CHECK(mds_index_add(&x, "C:\\m\\b\\x.trees.json", 7) != NULL);
    CHECK(mds_index_add(&x, "C:\\m\\c\\assets.xml", 7) != NULL);
    CHECK(mds_index_add(&x, "short", 9) == NULL); /* the name past the path's end */
    for (int i = 0; i < 100; i++) CHECK(mds_index_add(&x, "C:\\m\\d\\n.json", 7) != NULL); /* past the first growth */
    CHECK(x.n == 103);
    CHECK(mds_index_next(&x, "assets.xml", 0) == 0 && mds_index_next(&x, "assets.xml", 1) == 2);
    CHECK(mds_index_next(&x, "assets.xml", 3) == -1 && mds_index_next(&x, "*.trees.json", -4) == 1);
    mds_index_free(&x, free_text);
    CHECK(g_freed == 1 && x.n == 0 && x.f == NULL && x.cap == 0);
    mds_index_free(&x, NULL); /* an empty table twice */
    CHECK(mds_index_next(&x, "*.json", 0) == -1);
}

static int place_of(const char *record, MdsPlace *p, const char **why) {
    return mds_place_from_record(record, strlen(record), MAIN_DOCUMENT, p, why);
}

static void test_place(void) {
    MdsPlace p, q;
    const char *why;
    char text[400];
    mds_place_default(&p, NULL);
    CHECK(p.folder_count == 1 && !p.main_document[0]); /* an edition without one */
    mds_place_default(&p, MAIN_DOCUMENT);
    CHECK(p.folder_count == 1 && 0 == strcmp(p.folders[0], "mods") && 0 == strcmp(p.main_document, MAIN_DOCUMENT));
    mds_place_text(&p, text, sizeof(text));
    CHECK(0 == strcmp(text, "mods; main document main.json"));
    /* no record, no library, no documents: the default */
    CHECK(mds_place_from_record(NULL, 0, MAIN_DOCUMENT, &q, &why) == 0 && mds_place_equal(&p, &q));
    CHECK(place_of("{\"id\": \"sample\"}", &q, &why) == 0 && mds_place_equal(&p, &q));
    CHECK(place_of("{\"library\": {\"modules\": [\"trees\"]}}", &q, &why) == 0 && mds_place_equal(&p, &q));
    /* a "documents" or "library" elsewhere in the record is not the library's */
    CHECK(place_of("{\"options\": {\"library\": {\"documents\": {\"main_document\": \"x.json\"}}}}", &q, &why) == 0);
    CHECK(place_of("{\"documents\": {\"main_document\": \"x.json\"}, \"library\": {}}", &q, &why) == 0);
    CHECK(mds_place_equal(&p, &q));
    /* both fields */
    CHECK(place_of("{\"id\": \"anno1800\", \"library\": {\"documents\": {\"folders\": [\"branches/anno1800/data\", "
                   "\"mods\"], \"main_document\": \"anno1800-conversion.json\"}, \"settings\": {}}}",
                   &q, &why) == 1);
    CHECK(q.folder_count == 2 && 0 == strcmp(q.folders[0], "branches/anno1800/data") && 0 == strcmp(q.folders[1], "mods"));
    CHECK(0 == strcmp(q.main_document, "anno1800-conversion.json") && !mds_place_equal(&p, &q));
    mds_place_text(&q, text, sizeof(text));
    CHECK(0 == strcmp(text, "branches/anno1800/data, mods; main document anno1800-conversion.json"));
    /* one field: the other keeps its default */
    CHECK(place_of("{\"library\": {\"documents\": {\"main_document\": \"Main.JSON\"}}}", &q, &why) == 1);
    CHECK(mds_place_equal(&p, &q)); /* names compare without case, as the index does */
    CHECK(place_of("{\"library\":{\"documents\":{\"folders\":[\"b\"]}}}", &q, &why) == 1 && 0 == strcmp(q.folders[0], "b"));
    CHECK(0 == strcmp(q.main_document, MAIN_DOCUMENT));
    /* the add-on's second document: none by default, named by the record, shown in the log line, part of the equality */
    CHECK(!p.addon_document[0] && !q.addon_document[0]);
    CHECK(place_of("{\"library\": {\"documents\": {\"main_document\": \"m.json\", \"addon_document\": \"a.json\"}}}", &q,
                   &why) == 1);
    CHECK(0 == strcmp(q.main_document, "m.json") && 0 == strcmp(q.addon_document, "a.json") && !mds_place_equal(&p, &q));
    mds_place_text(&q, text, sizeof(text));
    CHECK(0 == strcmp(text, "mods; main document m.json, add-on document a.json"));
    mds_place_default(&p, MAIN_DOCUMENT);
    p.addon_document[0] = 0;
    CHECK(place_of("{\"library\": {\"documents\": {\"addon_document\": \"A.JSON\"}}}", &q, &why) == 1);
    CHECK(0 == strcmp(q.main_document, MAIN_DOCUMENT) && !mds_place_equal(&p, &q)); /* it alone makes the place differ */
}

/* a malformed or refused field: the default and a reason */
static void test_place_refused(void) {
    static const char *const bad[] = {
        "{\"library\": {\"documents\": \"mods\"}}",
        "{\"library\": {\"documents\": {\"folders\": \"mods\"}}}",
        "{\"library\": {\"documents\": {\"folders\": []}}}",
        "{\"library\": {\"documents\": {\"folders\": [\"../../Windows\"]}}}",
        "{\"library\": {\"documents\": {\"folders\": [\"C:/Windows\"]}}}",
        "{\"library\": {\"documents\": {\"folders\": [\"/abs\"]}}}",
        "{\"library\": {\"documents\": {\"folders\": [\"a\\\\..\\\\b\"]}}}",
        "{\"library\": {\"documents\": {\"folders\": [3]}}}",
        "{\"library\": {\"documents\": {\"folders\": [\"a\", \"b\", \"c\", \"d\", \"e\"]}}}",
        "{\"library\": {\"documents\": {\"main_document\": \"sub/x.json\"}}}",
        "{\"library\": {\"documents\": {\"main_document\": \"x.xml\"}}}",
        "{\"library\": {\"documents\": {\"main_document\": 7}}}",
        "{\"library\": {\"documents\": {\"folders\": [\"ok\"], \"main_document\": \"..json\"}}}",
        "{\"library\": {\"documents\": {\"addon_document\": \"sub/x.json\"}}}",
        "{\"library\": {\"documents\": {\"addon_document\": \"x.xml\"}}}",
        "{\"library\": {\"documents\": {\"addon_document\": 7}}}",
    };
    MdsPlace p, q;
    const char *why;
    mds_place_default(&p, MAIN_DOCUMENT);
    for (int i = 0; i < (int)(sizeof(bad) / sizeof(bad[0])); i++) {
        why = NULL;
        CHECK(place_of(bad[i], &q, &why) == -1);
        CHECK(mds_place_equal(&p, &q) && why && why[0]);
    }
    CHECK(mds_folder_ok("mods") && mds_folder_ok("branches/sample") && mds_folder_ok("a..b"));
    CHECK(!mds_folder_ok("") && !mds_folder_ok("..") && !mds_folder_ok("a/../b") && !mds_folder_ok("x|y"));
    CHECK(mds_document_name_ok("a.json") && !mds_document_name_ok(".json") && !mds_document_name_ok("a\\b.json"));
    /* a truncated record reads as far as it goes, and never past its length */
    const char *cut = "{\"library\": {\"documents\": {\"folders\": [\"branches/x\"], \"main_document\": \"y.json\"}}}";
    mds_place_from_record(cut, 30, MAIN_DOCUMENT, &q, &why);
    CHECK(mds_place_equal(&p, &q));
    CHECK(mds_place_from_record(cut, 45, MAIN_DOCUMENT, &q, &why) == -1 && mds_place_equal(&p, &q)); /* inside a folder's name */
}

/* the branch's names: the table prefix and the save prefix from the record, else the edition's */
static void test_branch_names(void) {
    static const char record[] = "{\"library\": {\"table_prefix\": \"Sample\", \"save_prefix\": \"SMPLE.\"}}";
    static const char other[] = "{\"library\": {\"table_prefix\": \"Anno1800\", \"save_prefix\": \"A1800.\"}}";
    static const char *const bad[] = {"{\"library\": {\"table_prefix\": \"Anno 1800\"}}",
                                      "{\"library\": {\"table_prefix\": \"1800\"}}",
                                      "{\"library\": {\"table_prefix\": \"\"}}",
                                      "{\"library\": {\"save_prefix\": \"A/1800.\"}}",
                                      "{\"library\": {\"save_prefix\": \"ABCDEFGHIJKLMNOPQRSTUVWXYZ.\"}}",
                                      "{\"library\": {\"save_prefix\": 7}}"};
    const char *why;
    MdsNames n;
    CHECK(mds_names_from_record(record, strlen(record), "Sample", "SMPLE.", &n, &why) == 1);
    CHECK(!strcmp(n.table_prefix, "Sample") && !strcmp(n.save_prefix, "SMPLE."));
    CHECK(mds_names_from_record(other, strlen(other), "Sample", "SMPLE.", &n, &why) == 1);
    CHECK(!strcmp(n.table_prefix, "Anno1800") && !strcmp(n.save_prefix, "A1800."));
    CHECK(mds_names_from_record(NULL, 0, "Sample", "SMPLE.", &n, &why) == 0 && !strcmp(n.save_prefix, "SMPLE."));
    CHECK(mds_names_from_record("{\"library\": {}}", 15, "Sample", "SMPLE.", &n, &why) == 0);
    for (size_t i = 0; i < sizeof(bad) / sizeof(bad[0]); i++) {
        CHECK(mds_names_from_record(bad[i], strlen(bad[i]), "Sample", "SMPLE.", &n, &why) == -1 && why[0]);
        CHECK(!strcmp(n.table_prefix, "Sample") && !strcmp(n.save_prefix, "SMPLE.")); /* the edition's stand */
    }
}

static void test_library_member(void) {
    const char *r = "{\"id\": \"x\", \"library\": {\"settings\": {\"trees\": 1}, \"modules\": []}, \"scenes\": []}", *end;
    const char *v = mds_library_member(r, strlen(r), "settings", &end);
    CHECK(v && *v == '{' && end > v && end[-1] == '}');
    CHECK(mds_library_member(r, strlen(r), "scenes", &end) == NULL);
    CHECK(mds_library_member("[1, 2]", 6, "settings", &end) == NULL);
    CHECK(mds_library_member("", 0, "settings", &end) == NULL);
}

/* the engine side's stubs: the user folder under the test's temp folder, the log, the switches, the registry */
int hlib_user_path(char *out, const char *rel) { return hlib_format(out, MAX_PATH, "%s\\%s", g_root, rel) > 0; }
void hlib_log(const char *msg) { (void)msg; }
void hlib_logf(const char *fmt, ...) { (void)fmt; }
int hlib_feature_on(const char *name) { return 0 == strcmp(name, "lifecycle"); }
int hlib_lifecycle_enabled(void) { return 1; }
void hlib_data_replaced(void) { InterlockedIncrement(&g_invalidated); }
int hlib_guarded(const char *site, HlibThunk fn, void *ctx) {
    (void)site;
    __try { /* the real guard's verdicts: a C++ exception is passed on */
        fn(ctx);
    } __except (hlib_fault_verdict(GetExceptionCode())) {
        return 0;
    }
    return 1;
}

static HANDLE g_holding, g_let_go;

static void hold(const char *path, void *ctx) {
    (void)path, (void)ctx;
    SetEvent(g_holding);
    WaitForSingleObject(g_let_go, 5000);
}
static DWORD WINAPI reader_holding(LPVOID p) {
    (void)p;
    hlib_mods_paths("*.json", hold, NULL);
    return 0;
}
static void count(const char *path, const char *text, size_t len, void *ctx) {
    (void)path, (void)text, (void)len;
    (*(int *)ctx)++;
}
static DWORD WINAPI reader_late(LPVOID p) {
    hlib_mods_each("*.json", count, p);
    return 0;
}

static int make_tree(void) {
    char path[MAX_PATH];
    DWORD n = GetTempPathA(MAX_PATH, path);
    if (!n || n > MAX_PATH - 40) return 0;
    hlib_format(g_root, MAX_PATH, "%smods_test_%lu", path, GetCurrentProcessId());
    hlib_format(path, MAX_PATH, "%s\\mods", g_root);
    CreateDirectoryA(g_root, NULL);
    CreateDirectoryA(path, NULL);
    hlib_format(path, MAX_PATH, "%s\\mods\\a.json", g_root);
    HANDLE h = CreateFileA(path, GENERIC_WRITE, 0, NULL, CREATE_ALWAYS, 0, NULL);
    DWORD w;
    if (h == INVALID_HANDLE_VALUE) return 0;
    WriteFile(h, "{}", 2, &w, NULL);
    CloseHandle(h);
    return 1;
}

static void remove_tree(void) {
    char path[MAX_PATH];
    hlib_format(path, MAX_PATH, "%s\\mods\\a.json", g_root);
    DeleteFileA(path);
    hlib_format(path, MAX_PATH, "%s\\mods", g_root);
    RemoveDirectoryA(path);
    RemoveDirectoryA(g_root);
}

/* A build that waits for its swap while a reader reads must not hold up a new reader: a module that reads the mods
   and asks the registry, which reads the main document on another thread, would otherwise wait in a circle. */
static void test_reader_beside_rebuild(void) {
    int got = 0;
    if (!make_tree()) {
        CHECK(!"the test's temp folder");
        return;
    }
    hlib_mods_index();
    CHECK(hlib_mods_generation() == 1);
    g_holding = CreateEventA(NULL, TRUE, FALSE, NULL);
    g_let_go = CreateEventA(NULL, TRUE, FALSE, NULL);
    HANDLE a = CreateThread(NULL, 0, reader_holding, NULL, 0, NULL);
    CHECK(WaitForSingleObject(g_holding, 2000) == WAIT_OBJECT_0);
    CHECK(hlib_mods_reindex_later("the test") && hlib_mods_reindex_pending());
    Sleep(300); /* the build walks and comes to its swap while the first reader still reads */
    HANDLE b = CreateThread(NULL, 0, reader_late, &got, 0, NULL);
    CHECK(WaitForSingleObject(b, 1500) == WAIT_OBJECT_0 && got == 1);
    CHECK(hlib_mods_generation() == 1); /* no swap under a reader */
    SetEvent(g_let_go);
    WaitForSingleObject(a, 5000);
    WaitForSingleObject(b, 5000);
    for (int i = 0; i < 500 && hlib_mods_reindex_pending(); i++) Sleep(10);
    CHECK(!hlib_mods_reindex_pending() && hlib_mods_generation() == 2 && g_invalidated == 1);
    got = 0;
    CHECK(hlib_mods_each("a.json", count, &got) == 1 && got == 1);
    CloseHandle(a), CloseHandle(b), CloseHandle(g_holding), CloseHandle(g_let_go);
    remove_tree();
}

static void test_game_entries(void) {
    MdsIndex x = {0};
    MdsFile *f = mds_index_add_game(&x, "branch:b", "data/r/", "data/r/data/x/ui/bindings.json");
    CHECK(f && !strcmp(f->path, "branch:b\\data\\x\\ui\\bindings.json") && !strcmp(f->name, "bindings.json"));
    CHECK(f && !strcmp(f->game, "data/r/data/x/ui/bindings.json"));
    CHECK(mds_index_add_game(&x, "branch:b", "data/r/", "data/other/a.json") == NULL); /* not below the root */
    CHECK(mds_index_add(&x, "C:\\m\\a.json", 5) && x.f[1].game == NULL);
    CHECK(mds_index_find(&x, "branch:b\\data\\x\\ui\\bindings.json") == 0 && mds_index_find(&x, "nothing") == -1);
    mds_index_free(&x, NULL);
}

/* the branch's tables through a stand-in of the game's read: indexed first, read on demand */
static const char *const k_tables[] = {"data/r/t.json", "data/r/assets.xml", "data/r/skip.txt"};
static volatile LONG g_tables_boom; /* the provider raises while the index is built: 1 a fault, 2 a C++ exception */
static int tables_count(void) {
    if (g_tables_boom) RaiseException(g_tables_boom == 1 ? EXCEPTION_ACCESS_VIOLATION : 0xE06D7363, 0, 0, NULL);
    return 3;
}
static const char *tables_path(int i) { return k_tables[i]; }
static char *tables_read(const char *game, size_t *len) {
    char *t = (char *)HeapAlloc(GetProcessHeap(), 0, 64);
    if (t) *len = (size_t)hlib_format(t, 64, "{\"from\": \"%s\"}", game);
    return t;
}
static const HlibModsTables k_provider = {"branch:b", "data/r/", tables_count, tables_path, tables_read};

static void test_tables(void) {
    size_t len = 0;
    int got = 0;
    if (!make_tree()) return;
    hlib_mods_tables_set(&k_provider);
    CHECK(hlib_mods_reindex_later("the tables"));
    for (int i = 0; i < 500 && hlib_mods_reindex_pending(); i++) Sleep(10);
    CHECK(hlib_mods_each("*.json", count, &got) == 2 && got == 2); /* the table and the mod's a.json */
    CHECK(hlib_mods_each("skip.txt", count, &got) == 0);              /* no kind the index keeps */
    char *t = hlib_mods_read("branch:b\\t.json", &len);
    CHECK(t && strstr(t, "data/r/t.json") && len == strlen(t));
    hlib_file_free(t);
    hlib_mods_tables_set(NULL);
    remove_tree();
}

/* A fault in a callback leaves neither the readers' lock nor the build lock held: the next build still swaps in. */
static void boom_path(const char *path, void *ctx) {
    (void)path, (void)ctx;
    RaiseException(EXCEPTION_ACCESS_VIOLATION, 0, 0, NULL);
}
static void boom_file(const char *path, const char *text, size_t len, void *ctx) {
    (void)path, (void)text, (void)len, (void)ctx;
    RaiseException(EXCEPTION_ACCESS_VIOLATION, 0, 0, NULL);
}
static int survives_paths(void) {
    __try {
        hlib_mods_paths("*.json", boom_path, NULL);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return 1;
    }
    return 0;
}
static int survives_each(void) {
    __try {
        hlib_mods_each("*.json", boom_file, NULL);
    } __except (EXCEPTION_EXECUTE_HANDLER) {
        return 1;
    }
    return 0;
}
static int rebuilt_within(uint32_t from, int ms) {
    for (int i = 0; i < ms / 10 && hlib_mods_generation() == from; i++) Sleep(10);
    return hlib_mods_generation() != from;
}
static void test_lock_on_fault(void) {
    uint32_t gen;
    if (!make_tree()) {
        CHECK(!"the test's temp folder");
        return;
    }
    hlib_mods_index();
    CHECK(survives_paths() && survives_each());
    gen = hlib_mods_generation();
    CHECK(hlib_mods_reindex_later("a callback fault") && rebuilt_within(gen, 3000)); /* a leaked reader keeps the swap out */
    for (int i = 0; i < 500 && hlib_mods_reindex_pending(); i++) Sleep(10);
    hlib_mods_tables_set(&k_provider);
    gen = hlib_mods_generation();
    for (LONG kind = 1; kind <= 2; kind++) { /* a fault (the guard takes it), then a C++ exception (the worker's own handler) */
        g_tables_boom = kind;
        CHECK(hlib_mods_reindex_later("a provider fault"));
        for (int i = 0; i < 500 && hlib_mods_reindex_pending(); i++) Sleep(10);
        g_tables_boom = 0;
        CHECK(hlib_mods_generation() == gen && !hlib_mods_reindex_pending());
    }
    CHECK(hlib_mods_reindex_later("after the fault") && rebuilt_within(gen, 3000)); /* a build lock never released would wait for ever */
    for (int i = 0; i < 500 && hlib_mods_reindex_pending(); i++) Sleep(10);
    hlib_mods_tables_set(NULL);
    remove_tree();
}

int main(void) {
    test_branch_names();
    test_names();
    test_index();
    test_game_entries();
    test_place();
    test_place_refused();
    test_library_member();
    test_reader_beside_rebuild();
    test_tables();
    test_lock_on_fault();
    HOSTTEST_END("mods_test");
}
