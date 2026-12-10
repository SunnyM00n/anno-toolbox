/* The live link's pipe and session file (livelink_session.h): Windows only, no engine call. pipe_run.py drives both
   through the stand-in game. Start at lls_open_pipe. */
#include "livelink_session.h"
#include "filewrite.h"
#include "game.h"
#include <sddl.h>
#include <stdio.h>
#include <stdlib.h>

static PSECURITY_DESCRIPTOR user_only(void) {
    HANDLE tok = NULL;
    DWORD n = 0;
    TOKEN_USER *u;
    char *sid = NULL, sddl[256];
    PSECURITY_DESCRIPTOR sd = NULL;
    if (!OpenProcessToken(GetCurrentProcess(), TOKEN_QUERY, &tok)) return NULL;
    GetTokenInformation(tok, TokenUser, NULL, 0, &n);
    u = (TOKEN_USER *)malloc(n ? n : 1);
    if (u && GetTokenInformation(tok, TokenUser, u, n, &n) && ConvertSidToStringSidA(u->User.Sid, &sid)) {
        snprintf(sddl, sizeof sddl, "D:P(A;;GA;;;%s)", sid); /* the one account that runs the game, nobody else */
        ConvertStringSecurityDescriptorToSecurityDescriptorA(sddl, SDDL_REVISION_1, &sd, NULL);
        LocalFree(sid);
    }
    free(u);
    CloseHandle(tok);
    return sd;
}

HANDLE lls_open_pipe(const char *name) {
    SECURITY_ATTRIBUTES sa = {sizeof sa, NULL, FALSE};
    sa.lpSecurityDescriptor = user_only();
    if (!sa.lpSecurityDescriptor) return INVALID_HANDLE_VALUE;
    HANDLE pipe = CreateNamedPipeA(name, PIPE_ACCESS_DUPLEX | FILE_FLAG_OVERLAPPED | FILE_FLAG_FIRST_PIPE_INSTANCE,
                                   PIPE_TYPE_BYTE | PIPE_READMODE_BYTE | PIPE_WAIT | PIPE_REJECT_REMOTE_CLIENTS, 1, 65536,
                                   65536, 0, &sa);
    LocalFree(sa.lpSecurityDescriptor);
    return pipe;
}

/* %LOCALAPPDATA%/<G_SESSION_FILE>, its two folders made; 0 when there is none or the path does not fit */
static int session_path(wchar_t *out) {
    wchar_t base[MAX_PATH];
    DWORD n = GetEnvironmentVariableW(L"LOCALAPPDATA", base, MAX_PATH);
    if (!n || n + sizeof G_SESSION_FILE + 1 >= MAX_PATH) return 0;
    swprintf(out, MAX_PATH, L"%ls/anno-live-link", base);
    CreateDirectoryW(out, NULL);
    swprintf(out, MAX_PATH, L"%ls/%hs", base, G_SESSION_DIR);
    CreateDirectoryW(out, NULL);
    swprintf(out, MAX_PATH, L"%ls/%hs", base, G_SESSION_FILE);
    return 1;
}

int lls_write_session(wchar_t *path, const char *text, int len) {
    /* whole or not at all: a client never reads half a token */
    return len > 0 && session_path(path) && hlib_replace_file_w(path, text, (size_t)len, 0, NULL);
}
