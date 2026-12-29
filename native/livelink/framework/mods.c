/* The mods as data: a walk over the branch's data place (the mods folder today) that indexes the files the modules
   read (every assets.xml and .json), the assets.xml texts kept while the modules come up (several modules read them)
   and whole-file reads. With the switch `lifecycle` on, the place can come from the branch record and the index is
   built again after an asset reload, on a thread of its own. A branch's tables in its archives come first, read
   through the game (hlib_mods_tables_set). A module reaches the mods' facts about its assets through its edition's
   own services. Never written. */
#include "hlib.h"
#include "framework.h"
#include "mods_logic.h"
#include "util.h"
#include <stdlib.h>
#include <string.h>

char *hlib_file_read(const char *path, size_t *len) {
    HANDLE h = CreateFileA(path, GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE, NULL, OPEN_EXISTING, 0, NULL);
    if (h == INVALID_HANDLE_VALUE) return NULL;
    LARGE_INTEGER sz;
    char *buf = NULL;
    if (GetFileSizeEx(h, &sz) && sz.QuadPart < (96LL << 20)) {
        buf = (char *)HeapAlloc(GetProcessHeap(), 0, (SIZE_T)sz.QuadPart + 1);
        DWORD got = 0;
        if (buf && !ReadFile(h, buf, (DWORD)sz.QuadPart, &got, NULL)) {
            HeapFree(GetProcessHeap(), 0, buf);
            buf = NULL;
        }
        if (buf) {
            buf[got] = 0;
            *len = got;
        }
    }
    CloseHandle(h);
    return buf;
}

void hlib_file_free(char *buf) {
    if (buf) HeapFree(GetProcessHeap(), 0, buf);
}

static MdsIndex g_index;
static MdsPlace g_place;
static const HlibModsTables *g_tables; /* the branch's tables in its archives, 0 none */
static int g_place_named;              /* 0: the default place, filled at the first build */
static volatile LONG g_generation;     /* 0 until the first build; moves with each build */
static SRWLOCK g_lock = SRWLOCK_INIT;  /* the index and the place; a build holds it only for the swap */
static SRWLOCK g_build = SRWLOCK_INIT; /* one build at a time */
static volatile LONG g_reindex_wanted, g_reindex_running;

/* A writer never queues on the readers' lock: a queued writer holds up every new reader, and a reader's callback that
   waits on a thread reading the mods too (the registry's read of the main document) would wait in a circle. */
static void write_begin(void) {
    while (!TryAcquireSRWLockExclusive(&g_lock)) Sleep(1);
}

static void walk(MdsIndex *x, const char *dir, int depth, int keep_texts) {
    char pat[MAX_PATH], path[MAX_PATH];
    WIN32_FIND_DATAA fd;
    int dl = lstrlenA(dir);
    if (dl > MAX_PATH - 8) return;
    hlib_format(pat, sizeof(pat), "%s\\*", dir);
    HANDLE h = FindFirstFileA(pat, &fd);
    if (h == INVALID_HANDLE_VALUE) return;
    do {
        int is_dir = (fd.dwFileAttributes & FILE_ATTRIBUTE_DIRECTORY) != 0;
        if (!mds_walk_enters(fd.cFileName, depth, is_dir) || dl + lstrlenA(fd.cFileName) + 2 >= MAX_PATH) continue;
        hlib_format(path, sizeof(path), "%s\\%s", dir, fd.cFileName);
        if (is_dir) {
            walk(x, path, depth + 1, keep_texts);
        } else if (mds_is_indexed(fd.cFileName)) {
            MdsFile *f = mds_index_add(x, path, dl + 1);
            if (f && keep_texts && 0 == lstrcmpiA(f->name, "assets.xml")) f->text = hlib_file_read(f->path, &f->len);
        }
    } while (FindNextFileA(h, &fd));
    FindClose(h);
}

static void place_default(MdsPlace *p) { mds_place_default(p, hlib_edition()->main_document); }

/* a table's bytes, or a file's on disk: NUL-terminated, hlib_file_free */
static char *read_file(const MdsFile *f, size_t *len) {
    if (!f->game) return hlib_file_read(f->path, len);
    return g_tables ? g_tables->read(f->game, len) : NULL;
}

/* the branch's tables first, so they come before a player's mod of the same name; none is read now but the asset
   patch, whose text is kept like a mod's */
static void add_tables(MdsIndex *x, int keep_texts) {
    for (int i = 0; g_tables && i < g_tables->count(); i++) {
        MdsFile *f = mds_index_add_game(x, g_tables->label, g_tables->root, g_tables->path(i));
        if (f && !mds_is_indexed(f->name)) {
            free(f->path);
            x->n--;
        } else if (f && keep_texts && 0 == lstrcmpiA(f->name, "assets.xml")) {
            f->text = read_file(f, &f->len);
        }
    }
}

/* a new table walked outside the readers' lock, then swapped in; the old one freed after */
static void rebuild(int keep_texts, const char *why) {
    char dir[MAX_PATH], where[MDS_FOLDERS * MDS_FOLDER_CAP + MDS_NAME_CAP + 32];
    MdsIndex fresh = {0}, old;
    MdsPlace place;
    DWORD t0 = GetTickCount();
    hlib_mods_place(&place);
    add_tables(&fresh, keep_texts);
    int tables = fresh.n;
    for (int i = 0; i < place.folder_count; i++)
        if (hlib_user_path(dir, place.folders[i])) walk(&fresh, dir, 0, keep_texts);
    if (tables) hlib_logf("mods: %d table(s) of the data set's archives indexed (%s), read through the game", tables, g_tables->label);
    write_begin();
    old = g_index;
    g_index = fresh;
    LONG gen = InterlockedIncrement(&g_generation);
    ReleaseSRWLockExclusive(&g_lock);
    mds_index_free(&old, hlib_file_free);
    unsigned ms = (unsigned)(GetTickCount() - t0);
    if (gen == 1 && !g_place_named) {
        hlib_logf("mods: %d file(s) indexed in %u ms", fresh.n, ms);
        return;
    }
    mds_place_text(&place, where, sizeof(where));
    if (gen == 1)
        hlib_logf("mods: %d file(s) indexed in %u ms from the data place (%s)", fresh.n, ms, where);
    else
        hlib_logf("mods: index built again (generation %d, after %s): %d file(s) in %u ms from %s", (int)gen, why, fresh.n,
                  ms, where);
}

void hlib_mods_index(void) {
    if (g_generation) return;
    AcquireSRWLockExclusive(&g_build);
    __try { /* a table's callback or the walk faulting must not leave the build lock held: the next build would spin */
        if (!g_generation) {
            write_begin();
            if (!g_place_named) place_default(&g_place);
            ReleaseSRWLockExclusive(&g_lock);
            rebuild(1, "this start");
        }
    } __finally {
        ReleaseSRWLockExclusive(&g_build);
    }
}

void hlib_mods_release(void) {
    hlib_mods_index();
    write_begin();
    for (int i = 0; i < g_index.n; i++) {
        hlib_file_free(g_index.f[i].text);
        g_index.f[i].text = NULL;
    }
    ReleaseSRWLockExclusive(&g_lock);
}

/* The readers' lock, taken once per thread: a reader's callback that reads the index again (a module asking the
   registry while it reads its files) must not queue behind a build that waits for the lock. */
static __declspec(thread) int t_reading;

static void read_begin(void) {
    if (!t_reading++) AcquireSRWLockShared(&g_lock);
}

static void read_end(void) {
    if (!--t_reading) ReleaseSRWLockShared(&g_lock);
}

int hlib_mods_paths(const char *file_name, HlibPathFn fn, void *ctx) {
    int n = 0;
    hlib_mods_index();
    read_begin();
    __try { /* the readers' lock is put back when a callback faults (the next writer would spin for ever) */
        for (int i = 0; (i = mds_index_next(&g_index, file_name, i)) >= 0; i++, n++) fn(g_index.f[i].path, ctx);
    } __finally {
        read_end();
    }
    return n;
}

/* the readers' lock held by the caller */
static int each_locked(const char *file_name, HlibFileFn fn, void *ctx) {
    int n = 0;
    for (int i = 0; (i = mds_index_next(&g_index, file_name, i)) >= 0; i++) {
        size_t len = g_index.f[i].len;
        char *own = NULL, *text = g_index.f[i].text;
        if (!text) text = own = read_file(&g_index.f[i], &len);
        if (!text) continue;
        __try {
            fn(g_index.f[i].path, text, len, ctx);
        } __finally {
            hlib_file_free(own);
        }
        n++;
    }
    return n;
}

int hlib_mods_each(const char *file_name, HlibFileFn fn, void *ctx) {
    hlib_mods_index();
    int n = 0;
    read_begin();
    __try {
        n = each_locked(file_name, fn, ctx);
    } __finally {
        read_end();
    }
    return n;
}

int hlib_main_document_each(HlibFileFn fn, void *ctx) {
    char name[MDS_NAME_CAP];
    int n = 0;
    hlib_mods_index();
    read_begin();
    __try {
        lstrcpynA(name, g_place.main_document, sizeof(name));
        n = each_locked(name, fn, ctx);
        if (g_place.addon_document[0]) { /* the add-on's own tables, after the main ones (a row read before is kept) */
            lstrcpynA(name, g_place.addon_document, sizeof(name));
            n += each_locked(name, fn, ctx);
        }
    } __finally {
        read_end();
    }
    return n;
}

char *hlib_mods_read(const char *path, size_t *len) {
    hlib_mods_index();
    char *text = NULL;
    read_begin();
    __try { /* the branch's table reader is a callback */
        int i = mds_index_find(&g_index, path);
        text = i >= 0 ? read_file(&g_index.f[i], len) : hlib_file_read(path, len);
    } __finally {
        read_end();
    }
    return text;
}

void hlib_mods_tables_set(const HlibModsTables *t) { g_tables = t; }

uint32_t hlib_mods_generation(void) { return (uint32_t)g_generation; }

void hlib_mods_place(MdsPlace *out) {
    read_begin();
    if (g_generation || g_place_named)
        *out = g_place;
    else
        place_default(out);
    read_end();
}

int hlib_mods_place_set(const MdsPlace *p) {
    MdsPlace now;
    if (!hlib_feature_on("lifecycle")) return 0;
    hlib_mods_place(&now);
    write_begin();
    g_place = *p;
    g_place_named = 1;
    ReleaseSRWLockExclusive(&g_lock);
    return mds_place_equal(&now, p) ? 1 : 2;
}

static void reindex_run(void *p) {
    AcquireSRWLockExclusive(&g_build);
    __try {
        rebuild(0, (const char *)p);
    } __finally {
        ReleaseSRWLockExclusive(&g_build);
    }
    hlib_data_replaced(); /* its table is read again from the new index at its next use */
}

static const char *s_reindex_why = "a request";

static DWORD WINAPI reindex_worker(LPVOID p) {
    (void)p;
    do {
        InterlockedExchange(&g_reindex_wanted, 0);
        __try { /* our own thread: the guard passes a C++ exception on, and nothing above would catch it */
            hlib_guarded("mods reindex", reindex_run, (void *)s_reindex_why);
        } __except (GetExceptionCode() == 0xE06D7363u ? EXCEPTION_EXECUTE_HANDLER : EXCEPTION_CONTINUE_SEARCH) {
            hlib_log("mods: the index build ended by an exception, the old index stays");
        }
        InterlockedExchange(&g_reindex_running, 0);
    } while (g_reindex_wanted && 0 == InterlockedExchange(&g_reindex_running, 1));
    return 0;
}

int hlib_mods_reindex_later(const char *why) {
    if (!hlib_lifecycle_enabled() || !g_generation) return 0; /* never built: the first use builds from the place */
    s_reindex_why = why;
    InterlockedExchange(&g_reindex_wanted, 1);
    if (0 == InterlockedExchange(&g_reindex_running, 1)) {
        HANDLE h = CreateThread(NULL, 0, reindex_worker, NULL, 0, NULL);
        if (!h) {
            InterlockedExchange(&g_reindex_running, 0);
            hlib_log("mods: no thread for building the index again, the old index stays");
            return 0;
        }
        CloseHandle(h);
    }
    return 1;
}

int hlib_mods_reindex_pending(void) { return g_reindex_wanted || g_reindex_running; }
