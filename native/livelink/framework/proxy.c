/* VERSION.dll shim for the game: Windows loads this in place of the system DLL because the executable imports
   VERSION.dll and its own directory is searched first. The 17 exports are assembly stubs (version_stubs.asm) that
   jump through a table filled here from the real %SystemRoot%\System32\version.dll, so the game's version calls work
   unchanged. DllMain then starts the core on a worker thread (core.c), which brings up the feature modules behind
   the build guard. Build: build.cmd. */
#include "framework.h"
#include "build117.h"
#include "hlib.h"
#include "instance_logic.h"

static const char *const g_names[] = {
    "GetFileVersionInfoA",        "GetFileVersionInfoByHandle",  "GetFileVersionInfoExA",
    "GetFileVersionInfoExW",      "GetFileVersionInfoSizeA",     "GetFileVersionInfoSizeExA",
    "GetFileVersionInfoSizeExW",  "GetFileVersionInfoSizeW",     "GetFileVersionInfoW",
    "VerFindFileA",               "VerFindFileW",                "VerInstallFileA",
    "VerInstallFileW",            "VerLanguageNameA",            "VerLanguageNameW",
    "VerQueryValueA",             "VerQueryValueW"};
FARPROC g_fn[17];

/* What an export does when the system DLL lacks it: fails as Windows' own missing function would (0, the last error
   ERROR_PROC_NOT_FOUND), instead of a jump to address 0. VerInstallFile's 0 means success, so it answers a failure bit. */
static DWORD WINAPI missing_export(void) {
    SetLastError(ERROR_PROC_NOT_FOUND);
    return 0;
}

static DWORD WINAPI missing_install(void) {
    SetLastError(ERROR_PROC_NOT_FOUND);
    return VIF_CANNOTREADSRC;
}

static FARPROC fallback(const char *name) {
    int install = !lstrcmpA(name, "VerInstallFileA") || !lstrcmpA(name, "VerInstallFileW");
    return (FARPROC)(void *)(install ? missing_install : missing_export);
}

static int resolve_real(void) {
    char sys[MAX_PATH];
    UINT n = GetSystemDirectoryA(sys, MAX_PATH);
    HMODULE real = NULL;
    int found = 0;
    if (n > 0 && n < MAX_PATH - 16) {
        lstrcatA(sys, "\\version.dll"); /* the loader takes backslashes only in a full path */
        real = LoadLibraryA(sys);
    }
    for (int i = 0; i < (int)(sizeof(g_names) / sizeof(g_names[0])); i++) {
        g_fn[i] = real ? GetProcAddress(real, g_names[i]) : NULL;
        if (g_fn[i]) found++;
        else g_fn[i] = fallback(g_names[i]);
    }
    return found;
}

static volatile LONG g_second; /* another game process runs: this one does nothing but pass the version calls on */

#ifdef G_INSTANCE_MUTEX
/* 1 when the game's own mutex opens, with the access the game's own check asks for; never created here (the game
   creates it). A refused open counts as no other instance, as it does for the game. */
static int mutex_exists(const char *name) {
    HANDLE h = OpenMutexA(T_INSTANCE_MUTEX_ACCESS, FALSE, name);
    if (!h) return 0;
    CloseHandle(h);
    return 1;
}

/* The one line of a second instance, in a file of its own: no helper-library.log line, no held lines, no recovery */
static void log_second(void) {
    char path[MAX_PATH], line[200];
    int n = ins_line(line, (int)sizeof(line), GetCurrentProcessId());
    OutputDebugStringA(line);
    if (!hlib_user_path(path, G_LOG_SECOND_FILE)) return;
    /* Only its own file, and only in a `log` folder that is there: a second instance creates no folder, so without
       one it writes nothing at all (CreateFile does not make folders) */
    HANDLE h = CreateFileA(path, FILE_APPEND_DATA, FILE_SHARE_READ | FILE_SHARE_WRITE, NULL, OPEN_ALWAYS,
                           FILE_ATTRIBUTE_NORMAL, NULL);
    if (h == INVALID_HANDLE_VALUE) return;
    DWORD w;
    WriteFile(h, line, (DWORD)n, &w, NULL);
    CloseHandle(h);
}
#endif

BOOL WINAPI DllMain(HINSTANCE inst, DWORD reason, LPVOID reserved) {
    if (reason == DLL_PROCESS_ATTACH) {
        HMODULE self;
        int found;
        DisableThreadLibraryCalls(inst);
#ifdef G_INSTANCE_MUTEX
        if (ins_is_second(mutex_exists, G_INSTANCE_MUTEX)) {
            /* the game ends this process at its first step: pinned and passing the version calls on, nothing else */
            InterlockedExchange(&g_second, 1);
            GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_PIN | GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS, (LPCSTR)(uintptr_t)DllMain, &self);
            resolve_real();
            log_second();
            return TRUE;
        }
#endif
        hlib_log_hold(); /* until the watcher knows the Documents folder */
        /* pinned: a FreeLibrary must not unload an image the game has been made to call */
        if (!GetModuleHandleExA(GET_MODULE_HANDLE_EX_FLAG_PIN | GET_MODULE_HANDLE_EX_FLAG_FROM_ADDRESS, (LPCSTR)(void *)DllMain, &self))
            hlib_log("could not pin the library in the process");
        found = resolve_real();
        if (found < (int)(sizeof(g_names) / sizeof(g_names[0])))
            hlib_logf("the system version.dll gave %d of its %d functions; the others fail as missing", found,
                       (int)(sizeof(g_names) / sizeof(g_names[0])));
        char exe[MAX_PATH];
        DWORD n = GetModuleFileNameA(NULL, exe, MAX_PATH);
        if (n == 0 || n >= MAX_PATH) lstrcpyA(exe, "an executable whose path could not be read");
        hlib_logf("loaded into %s (exe base %p), %s%s build %08x, save format %d", exe, (void *)GetModuleHandleA(NULL),
                   HLIB_VERSION, HLIB_RELEASE_TEXT, hlib_library_build(), HLIB_SAVE_FORMAT);
        if (hlib_edition()->attach) hlib_edition()->attach(); /* what must stand before the game reads its first file */
        hlib_core_start();
    } else if (reason == DLL_PROCESS_DETACH && !InterlockedCompareExchange(&g_second, 0, 0)) {
        /* pinned, so this is the process's end; a FreeLibrary (reserved 0) reaches here only when the pin failed: the
           re-pointed thunks and redirected slots are put back */
        hlib_tools_stop(); /* the link's session file goes with the game, however it ends */
        hlib_log_release(); /* a game that ended before the watcher got there keeps its lines */
        if (!reserved) hlib_logf("unloading: %d thunk(s) and %d table slot(s) put back", hlib_thunks_restore(), hlib_slot_layers_restore());
        else hlib_log("unloading");
    }
    return TRUE;
}
