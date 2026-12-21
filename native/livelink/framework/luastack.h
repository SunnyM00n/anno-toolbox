/* The script stack, read and written the way the engine's own inline code does it: 16-byte values from
   the frame's base to its top, a type tag in each, the call info's top kept at least as high as the
   stack's. No game dependency, so the host test runs these on a fake state; the layout is in targets.h. */
#ifndef HLIB_LUASTACK_H
#define HLIB_LUASTACK_H

#include <stdint.h>
#include <string.h>
#include "targets.h"

#define LS_FIELD(L, off) (*(unsigned char **)((unsigned char *)(L) + (off)))

static int ls_gettop(void *L) {
    return (int)((LS_FIELD(L, T_LUA_OFF_TOP) - LS_FIELD(L, T_LUA_OFF_BASE)) / T_LUA_TV_SIZE);
}

/* 1 when n more values fit below the stack's end without growing it */
static int ls_room(void *L, int n) {
    return LS_FIELD(L, T_LUA_OFF_STACK_LAST) - LS_FIELD(L, T_LUA_OFF_TOP) > (long long)n * T_LUA_TV_SIZE;
}

/* the value at a 1-based index of the frame, 0 when outside it */
static unsigned char *ls_slot(void *L, int i) {
    if (i < 1 || i > ls_gettop(L)) return 0;
    return LS_FIELD(L, T_LUA_OFF_BASE) + (size_t)(i - 1) * T_LUA_TV_SIZE;
}

static int ls_tag(void *L, int i) {
    unsigned char *v = ls_slot(L, i);
    return v ? *(int *)(v + T_LUA_OFF_TAG) : -1;
}

static void ls_settop(void *L, int n) {
    if (n >= 0 && n <= ls_gettop(L)) LS_FIELD(L, T_LUA_OFF_TOP) = LS_FIELD(L, T_LUA_OFF_BASE) + (size_t)n * T_LUA_TV_SIZE;
}

/* one value on top: 8 bytes of payload, 4 zero bytes, the tag */
static void ls_push_raw(void *L, uint64_t bits, int tag) {
    unsigned char *top = LS_FIELD(L, T_LUA_OFF_TOP);
    unsigned char *ci = LS_FIELD(L, T_LUA_OFF_CI);
    memcpy(top, &bits, 8);
    *(int *)(top + 8) = 0;
    *(int *)(top + T_LUA_OFF_TAG) = tag;
    top += T_LUA_TV_SIZE;
    LS_FIELD(L, T_LUA_OFF_TOP) = top;
    if (ci && LS_FIELD(ci, T_LUA_OFF_CI_TOP) < top) LS_FIELD(ci, T_LUA_OFF_CI_TOP) = top;
}

static void ls_push_number(void *L, double v) {
    uint64_t bits;
    memcpy(&bits, &v, 8);
    ls_push_raw(L, bits, T_LUA_TAG_NUMBER);
}

static void ls_push_bool(void *L, int b) { ls_push_raw(L, b ? 1u : 0u, T_LUA_TAG_BOOLEAN); }
static void ls_push_nil(void *L) { ls_push_raw(L, 0, T_LUA_TAG_NIL); }
static void ls_push_lightud(void *L, void *p) { ls_push_raw(L, (uint64_t)(uintptr_t)p, T_LUA_TAG_LIGHTUD); }

/* Index of the first argument: a call with a colon passes the table first, a call with a dot does not. */
static int ls_first_arg(void *L) { return ls_tag(L, 1) == T_LUA_TAG_TABLE ? 2 : 1; }

/* The frame of the library's own UI call running on this thread and the typed text it passed, 0 none (util.c).
   Whoever builds such a frame sets both around the call and puts the previous ones back. */
extern __declspec(thread) const void *ls_ui_frame;
extern __declspec(thread) const char *ls_ui_typed;
/* The buffer the running UI call's string result goes into, and its size and length, 0 none (util.c). */
extern __declspec(thread) char *ls_ui_out;
extern __declspec(thread) int ls_ui_out_cap, ls_ui_out_len;

/* The text the library's own UI call passed at index i: a light pointer to it, since its frame holds no script
   strings. Any other state or light pointer is not read. 1 copied into out (cut to cap). */
static int ls_ui_text(void *L, int i, char *out, int cap) {
    unsigned char *v = ls_slot(L, i);
    const char *s;
    if (cap < 1 || L != ls_ui_frame || !v || *(int *)(v + T_LUA_OFF_TAG) != T_LUA_TAG_LIGHTUD) return 0;
    memcpy(&s, v, sizeof(s));
    if (!s || s != ls_ui_typed) return 0;
    int k = 0;
    for (; k < cap - 1 && s[k]; k++) out[k] = s[k];
    out[k] = 0;
    return 1;
}

/* A string a script function pushes while the library's own UI call runs: the frame holds no script strings, so the
   bytes go into the call's buffer (cut to its size, never inside a UTF-8 character) and a light pointer to it takes
   the place. -1 not such a frame (the engine's push is the caller's), else 0 failed or 1 taken. */
static int ls_ui_capture(void *L, const char *s, int len) {
    if (!ls_ui_out || ls_ui_out_cap < 1 || L != ls_ui_frame) return -1;
    if (!s || len < 0 || !ls_room(L, 1)) return 0;
    int n = len < ls_ui_out_cap - 1 ? len : ls_ui_out_cap - 1;
    while (n < len && n > 0 && ((unsigned char)s[n] & 0xc0) == 0x80) n--; /* the cut fell inside a character */
    memcpy(ls_ui_out, s, (size_t)n);
    ls_ui_out[n] = 0;
    ls_ui_out_len = n;
    ls_push_lightud(L, ls_ui_out);
    return 1;
}

static int ls_number(void *L, int i, double *out) {
    unsigned char *v = ls_slot(L, i);
    if (!v || *(int *)(v + T_LUA_OFF_TAG) != T_LUA_TAG_NUMBER) return 0;
    memcpy(out, v, 8);
    return 1;
}

#endif
