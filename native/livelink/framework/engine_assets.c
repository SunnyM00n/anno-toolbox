/* The engine's assets and properties, read by mirroring the engine's own access, under the caller's SEH: the lookups
   (off while an asset reload holds), a property's value and the engine's two string layouts. The others:
   engine_session.c, engine_participants.c, engine_world.c, engine_object.c, engine_storage.c. Start at hlib_asset. */
#include "hlib.h"
#include "framework.h"
#include "enginestr_logic.h"
#include "targets.h"
#include "util.h"

static void **asset_manager(void) {
    unsigned char *base = hlib_image_base();
    if (!base) return NULL;
    void *am = *(void **)(base + T_ASSET_MANAGER_RVA);
    if (!am) return NULL;
    void **vt = *(void ***)am;
    if (!hlib_in_image(vt) || !hlib_in_image(vt[T_ASSET_VT_GETASSET]) ||
        !hlib_in_image(vt[T_ASSET_VT_GETASSETS_OF_TEMPLATE]))
        return NULL;
    return (void **)am;
}

static volatile LONG g_reload_pending, g_reload_started, g_reload_gen;
static volatile ULONGLONG g_reload_since;

void hlib_asset_reload_begin(void) {
    InterlockedExchange64((volatile LONG64 *)&g_reload_since, (LONG64)GetTickCount64());
    InterlockedExchange(&g_reload_started, 0);
    InterlockedExchange(&g_reload_pending, 1);
}

void hlib_asset_reload_started(void) {
    if (g_reload_pending) InterlockedExchange(&g_reload_started, 1);
}

void hlib_asset_reload_end(void) {
    InterlockedIncrement(&g_reload_gen);
    InterlockedExchange(&g_reload_started, 0);
    InterlockedExchange(&g_reload_pending, 0);
    hlib_data_replaced(); /* our asset records point into the data the reload replaced */
    hlib_mods_reindex_later("the asset reload"); /* with the switch lifecycle on: the mod set may have changed */
}

int hlib_asset_reload_pending(void) {
    if (hlib_reload_holds(g_reload_pending, g_reload_started, (uint64_t)g_reload_since, GetTickCount64(),
                           HLIB_RELOAD_PENDING_MAX_MS))
        return 1;
    if (!g_reload_pending) return 0;
    hlib_log("asset reload: the engine began no rebuild in 90 s, the asset lookups work again");
    hlib_asset_reload_end();
    return 0;
}

uint32_t hlib_asset_generation(void) { return (uint32_t)g_reload_gen; }

void *hlib_asset(uint32_t guid) {
    if (hlib_asset_reload_pending()) return NULL;
    void **am = asset_manager();
    if (!am) return NULL;
    void **vt = *(void ***)am;
    return ((void *(*)(void *, unsigned))vt[T_ASSET_VT_GETASSET])(am, guid);
}

void *hlib_assets_of_template(uint16_t tmpl) {
    if (hlib_asset_reload_pending()) return NULL;
    void **am = asset_manager();
    if (!am) return NULL;
    void **vt = *(void ***)am;
    return ((void *(*)(void *, unsigned))vt[T_ASSET_VT_GETASSETS_OF_TEMPLATE])(am, tmpl);
}

/* Property container at asset+8; mode byte +0x28 is 0 for up to 3 inline (id,value) pairs, 1 for a
   sorted vector of 16-byte entries. Returns the value pointer or 0. */
void *hlib_prop(void *asset, uint16_t id) {
    if (!asset) return NULL;
    unsigned char *c = (unsigned char *)asset + T_OFF_ASSET_PROPS;
    if (c[T_OFF_PROPC_MODE] == 0) {
        unsigned long long n = *(unsigned long long *)(c + T_OFF_PROPC_COUNT);
        for (unsigned long long i = 0; i < n && i < T_PROPC_INLINE; i++)
            if (((unsigned short *)c)[i] == id) return ((void **)c)[i + 1];
        return NULL;
    }
    if (c[T_OFF_PROPC_MODE] != 1) return NULL;
    unsigned char *b = *(unsigned char **)c, *e = *(unsigned char **)(c + T_OFF_PROPC_END);
    for (int k = 0; b && b < e && k < HLIB_WALK_MAX; b += T_PROPC_ENTRY, k++)
        if (*(unsigned short *)b == id) return *(unsigned char **)(b + T_OFF_PROPC_VALUE);
    return NULL;
}

/* MSVC std::string / std::wstring keep the data inline until the capacity passes the small buffer (enginestr_logic.h) */
static const HlibEStrLayout k_str = HLIB_ESTR_NARROW;
static const HlibEStrLayout k_wstr = HLIB_ESTR_WIDE;

int hlib_narrow_wstr(const void *s, char *out, int cap) {
    size_t n;
    const uint16_t *p = (const uint16_t *)hlib_estr_data(s, &k_wstr, HLIB_ESTR_MAX, &n);
    if (cap < 1) return 0;
    out[0] = 0;
    return p ? hlib_u16_to_ascii(p, n, out, cap) : 0;
}

int hlib_narrow_str(const void *s, char *out, int cap) { return hlib_estr_copy(s, &k_str, out, cap); }
