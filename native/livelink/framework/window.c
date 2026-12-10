/* The game's window (hlib.h hlib_game_window): the process's top windows read without a message to their thread, and
   the one a caller needs picked (window_logic.c). The title is read with InternalGetWindowText, never GetWindowTextW,
   which sends WM_GETTEXT to the window's own thread and can stall the frame of the thread that asks. */
#include "hlib.h"
#include "window_logic.h"

#define GW_WINDOWS_MAX 32 /* top windows of the process looked at; the game has a few */

typedef struct {
    DWORD pid;
    int n;
    HWND handle[GW_WINDOWS_MAX];
    GwWindow window[GW_WINDOWS_MAX];
} GwList;

static BOOL CALLBACK collect(HWND h, LPARAM p) {
    GwList *list = (GwList *)p;
    GwWindow *w;
    DWORD pid = 0;
    WCHAR one[2];
    RECT rc;
    GetWindowThreadProcessId(h, &pid);
    if (pid != list->pid) return TRUE;
    if (list->n >= GW_WINDOWS_MAX) return FALSE;
    w = &list->window[list->n];
    w->visible = IsWindowVisible(h) != 0;
    w->owned = GetWindow(h, GW_OWNER) != NULL;
    w->titled = w->visible && InternalGetWindowText(h, one, 2) > 0;
    w->width = w->height = 0;
    if (w->visible && GetClientRect(h, &rc)) w->width = rc.right - rc.left, w->height = rc.bottom - rc.top;
    list->handle[list->n++] = h;
    return TRUE;
}

HWND hlib_game_window(int how, int *width, int *height) {
    GwList list = {GetCurrentProcessId(), 0};
    int at;
    EnumWindows(collect, (LPARAM)&list);
    at = gw_pick(list.window, list.n, how == HLIB_WINDOW_LARGEST);
    if (width) *width = at < 0 ? 0 : (int)list.window[at].width;
    if (height) *height = at < 0 ? 0 : (int)list.window[at].height;
    return at < 0 ? NULL : list.handle[at];
}
