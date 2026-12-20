/* Engine access to the stocks: a participant's meta economy, the storage nodes of objects and islands, the
   transporters and the unlock state. Reads mirror the engine's own, under the caller's SEH. */
#include "hlib.h"
#include "targets.h"
#include "util.h"

static char *storage_entry(char *node, uint32_t product);

/* the economy manager's entry of a participant's meta economy (the engine's lookup for the acting participant) */
static char *meta_entry(uint32_t participant) {
    void **h = (void **)hlib_target(T_DATA_ECONOMY);
    if (!h || !*h || !participant) return NULL;
    char *em = (char *)*h - 8, *b = *(char **)(em + T_OFF_EM_META), *e = *(char **)(em + T_OFF_EM_META + 8);
    for (int k = 0; b && b < e && k < 256; b += T_META_ENTRY, k++)
        if (*(uint32_t *)b == participant) return *(char **)(b + T_OFF_META_ECONOMY);
    return NULL;
}

static int user_ptr(const void *p) { return (uintptr_t)p >= 0x10000 && (uintptr_t)p < 0x7fffffff0000ULL; }

/* The meta economy the library may read: the storage node's class (its add slot and the node's own), or, since the
   first session (2026-10-27) found the player's of another class, any whose map reads as a storage node's and holds
   the money. The engine's own add calls slot 24 on whatever the lookup gives, so the add stays the engine's. */
static int meta_class(char *econ) {
    void **vt = econ ? *(void ***)econ : NULL;
    if (!vt || !hlib_in_image(vt) || !hlib_target(T_META_ADD) || !hlib_target(T_STORAGE_ADD)) return 0;
    if (vt[T_VT_META_ADD] == hlib_target(T_META_ADD) && vt[T_VT_STORAGE_ADD] == hlib_target(T_STORAGE_ADD)) return 1;
    unsigned long long mask = *(unsigned long long *)(econ + T_OFF_SN_MASK);
    if (!hlib_in_image(vt[T_VT_META_ADD]) || !user_ptr(*(void **)(econ + T_OFF_SN_BUCKETS)) || !user_ptr(*(void **)(econ + T_OFF_SN_END)) ||
        mask > 0xfffff || (mask & (mask + 1)))
        return 0;
    return storage_entry(econ, T_PRODUCT_MONEY) ? 2 : 0;
}

static char *meta_economy(uint32_t participant) {
    static int n_layout;
    char *econ = meta_entry(participant);
    int kind = meta_class(econ);
    if (kind == 2) hlib_log_n(&n_layout, 1, "economy: the meta economy of participant %u is read by its layout", participant);
    return kind ? econ : NULL;
}

/* why meta_economy finds nothing, for a log line (the first run of the info bar read no money and said nothing) */
const char *hlib_meta_why(uint32_t participant) {
    void **h = (void **)hlib_target(T_DATA_ECONOMY);
    if (!h || !*h) return "the economy manager is not there";
    if (!participant) return "no participant yet (read again on the next frame)";
    if (!hlib_target(T_META_ADD) || !hlib_target(T_STORAGE_ADD)) return "the meta storage targets are unresolved";
    char *em = (char *)*h - 8, *b = *(char **)(em + T_OFF_EM_META), *e = *(char **)(em + T_OFF_EM_META + 8);
    if (!b || b >= e) return "the economy manager lists no meta economy yet";
    static char buf[200];
    char *econ = meta_entry(participant);
    void **vt = econ ? *(void ***)econ : NULL;
    if (vt && hlib_in_image(vt)) {
        return "the meta economy of the participant is not a storage node of the expected class and its map does not read as one";
    }
    if (econ) return "the meta economy of the participant has no vtable in the image";
    hlib_format(buf, (int)sizeof(buf), "%d meta economies listed (the first for %u), none for participant %u", (int)((e - b) / 16),
                 *(uint32_t *)b, participant);
    return buf;
}

/* the storage node's entry of a product: its hash map, the bucket walked from its last node back to its first */
static char *storage_entry(char *node, uint32_t product) {
    unsigned long long h = 0xcbf29ce484222325ULL;
    for (int i = 0; i < 4; i++) h = (h ^ ((product >> (8 * i)) & 0xff)) * 0x100000001b3ULL;
    char *end = *(char **)(node + T_OFF_SN_END), *buckets = *(char **)(node + T_OFF_SN_BUCKETS);
    unsigned long long mask = *(unsigned long long *)(node + T_OFF_SN_MASK);
    if (!buckets) return NULL;
    char **bk = (char **)(buckets + ((h & mask) << 4));
    char *it = bk[1];
    for (int k = 0; it && it != end && k < HLIB_WALK_MAX; k++) {
        if (*(uint32_t *)(it + T_OFF_SNE_KEY) == product) return it;
        if (it == bk[0]) break;
        it = *(char **)(it + 8);
    }
    return NULL;
}

/* a storage node the library reads: its add slot is the node's own or the island storage's */
static int known_storage(void *node) {
    void **vt = node ? *(void ***)node : NULL;
    return vt && hlib_in_image(vt) && hlib_target(T_STORAGE_ADD) &&
           (vt[T_VT_STORAGE_ADD] == hlib_target(T_STORAGE_ADD) || vt[T_VT_STORAGE_ADD] == hlib_target(T_AREA_ECONOMY_ADD));
}

void *hlib_obj_storage(void *obj) {
    char *ln = (char *)hlib_obj_component(obj, HLIB_COMP_LOGISTIC);
    return ln && known_storage(ln + T_OFF_LN_STORAGE) ? ln + T_OFF_LN_STORAGE : NULL;
}

void *hlib_area_storage(int area_id) {
    char *a = area_id > 0 ? (char *)hlib_area(area_id) : NULL;
    void *s = a ? *(void **)(a + T_OFF_AREA_STORAGE) : NULL;
    return known_storage(s) ? s : NULL;
}

int hlib_storage_amount(void *storage, uint32_t product, int *capacity) {
    if (!known_storage(storage)) return -1;
    char *e = storage_entry((char *)storage, product);
    if (capacity) *capacity = e ? *(int *)(e + T_OFF_SNE_CAPACITY) : 0;
    return e ? *(int *)(e + T_OFF_SNE_AMOUNT) : 0;
}

/* The sum of the reservations other orders hold on a good: the good's entry keeps a list of 0x28-byte items, amount
   at +0x20. One item's flag at +0x24 is not identified, so every item counts [?]. */
int hlib_storage_reserved(void *storage, uint32_t product) {
    if (!known_storage(storage)) return -1;
    char *e = storage_entry((char *)storage, product);
    if (!e) return 0;
    char *it = *(char **)(e + T_OFF_SNE_RESERVED), *end = *(char **)(e + T_OFF_SNE_RESERVED + 8);
    long long sum = 0;
    for (int k = 0; it && it < end && k < HLIB_WALK_MAX; it += T_RESERVED_STRIDE, k++) sum += *(int *)(it + T_OFF_RESERVED_AMOUNT);
    return sum < 0 ? 0 : sum > 0x7fffffff ? 0x7fffffff : (int)sum;
}

int hlib_storage_change(void *storage, uint32_t product, int amount) {
    if (!known_storage(storage) || !product || !amount) return 0;
    long long result[4] = {0}, info[8] = {0}; /* the result and the transfer's record, zeroed as the engine's own adds */
    typedef void (*ChangeFn)(void *, void *, void *, uint32_t, int, int, int);
    void **vt = *(void ***)storage;
    ChangeFn f = (ChangeFn)vt[amount > 0 ? T_VT_STORAGE_ADD : T_VT_STORAGE_TAKE];
    f(storage, result, info, product, amount > 0 ? amount : -amount, T_STORAGE_REASON_TRANSPORT, 0);
    return 1;
}

int hlib_transporters_free(void *obj) {
    int (*mx)(void *, int) = (int (*)(void *, int))hlib_target(T_LN_MAX_TRANSPORTERS);
    long long (*cur)(void *, int) = (long long (*)(void *, int))hlib_target(T_LN_CUR_TRANSPORTERS);
    void *ln = hlib_obj_component(obj, HLIB_COMP_LOGISTIC);
    return ln && mx && cur ? mx(ln, 0) - (int)cur(ln, 0) : -1;
}

int hlib_transporters_out(void *obj) {
    long long (*cur)(void *, int) = (long long (*)(void *, int))hlib_target(T_LN_CUR_TRANSPORTERS);
    void *ln = obj ? hlib_obj_component(obj, HLIB_COMP_LOGISTIC) : NULL;
    return ln && cur ? (int)cur(ln, 0) : -1;
}

int hlib_meta_amount(uint32_t participant, uint32_t product, int *capacity) {
    char *econ = meta_economy(participant);
    if (!econ) return -1;
    char *e = storage_entry(econ, product);
    if (capacity) *capacity = e ? *(int *)(e + T_OFF_SNE_CAPACITY) : 0;
    return e ? *(int *)(e + T_OFF_SNE_AMOUNT) : 0;
}

int hlib_meta_add(uint32_t participant, uint32_t product, int amount) {
    char *econ = meta_economy(participant);
    if (!econ || !product || !amount) return 0;
    uint32_t old = hlib_set_participant(participant);
    __try {
        ((void (*)(void *, uint32_t, int))(*(void ***)econ)[T_VT_META_ADD])(econ, product, amount);
    } __finally {
        hlib_set_participant(old); /* the guard puts the scope back, not the participant */
    }
    return 1;
}

int hlib_asset_unlocked(uint32_t participant, uint32_t guid) {
    unsigned long long (*f)(void *, uint32_t, int) = (unsigned long long (*)(void *, uint32_t, int))hlib_target(T_ASSET_UNLOCKED);
    if (!f || !guid) return -1;
    uint32_t old = hlib_set_participant(participant);
    int r = 0;
    __try {
        r = (int)(f(NULL, guid, 0) & 0xff) != 0;
    } __finally {
        hlib_set_participant(old);
    }
    return r;
}

int hlib_unlock_thread(void) {
    char (*f)(unsigned long long) = (char (*)(unsigned long long))hlib_target(T_THREAD_IS);
    return f && f(T_THREAD_UNLOCKS) != 0;
}
