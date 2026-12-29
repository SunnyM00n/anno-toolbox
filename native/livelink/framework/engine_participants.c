/* The participants, read from the game's participant manager as its own script bindings read it (any thread, under
   the caller's SEH): the list, the humans, the lead, and the thread's acting participant. Start at
   hlib_participant_info. */
#include "hlib.h"
#include "framework.h"
#include "targets.h"
#include "util.h"

/* Participants: read from the game's participant manager, as its own script bindings read it (any
   thread; callers hold the SEH guard). Kind from the asset's profile type, a rival's difficulty from the
   difficulty template among its bases (targets.h). */
static HlibAiRulesFn s_rules;
void hlib_participant_rules(HlibAiRulesFn fn) { s_rules = fn; }

void *hlib_participant_manager(void) {
    void **h = (void **)hlib_target(T_DATA_LOCAL_PLAYER);
    return h && *h ? (char *)*h - T_OFF_PM_HOLDER : NULL;
}

int hlib_participant_count(void *session) {
    (void)session;
    char *m = (char *)hlib_participant_manager();
    if (!m) return 0;
    char *b = *(char **)(m + T_OFF_PM_LIST), *e = *(char **)(m + T_OFF_PM_LIST + 8);
    long long n = b && e > b ? (e - b) / T_PM_ENTRY_SIZE : 0;
    return n > HLIB_WALK_MAX ? 0 : (int)n;
}

uint32_t hlib_local_participant(void) {
    char *m = (char *)hlib_participant_manager();
    return m ? *(uint32_t *)(m + T_OFF_PLAYER_INDEX) : 0;
}

static uint32_t asset_guid(void *asset) {
    char *std = (char *)hlib_prop(asset, T_PROP_STANDARD);
    return std ? *(uint32_t *)(std + T_OFF_PROPVAL_DATA) : 0;
}

int hlib_participant_info(void *session, int index, HlibParticipant *out) {
    char *m = (char *)hlib_participant_manager();
    if (!m || index < 0 || index >= hlib_participant_count(session)) return 0;
    uint32_t guid = *(uint32_t *)(*(char **)(m + T_OFF_PM_LIST) + (size_t)index * T_PM_ENTRY_SIZE);
    char *asset = (char *)hlib_asset(guid);
    char *pp = asset ? (char *)hlib_prop(asset, T_PROP_PARTICIPANT) : NULL;
    uint32_t chain[6];
    int n = 0;
    for (char *a = asset; a && n < 6; a = *(char **)(a + T_OFF_ASSET_BASE)) chain[n++] = asset_guid(a);
    out->index = index;
    out->guid = guid;
    out->kind = pp ? *(int16_t *)(pp + T_OFF_PARTICIPANT_KIND) : -1;
    out->is_ai = hlib_kind_is_ai(out->kind);
    out->profile = out->is_ai ? guid : 0;
    out->difficulty =
        out->kind == HLIB_PK_SECOND ? hlib_rival_rank(chain, n, T_RIVAL_EASY, T_RIVAL_MEDIUM, T_RIVAL_HARD) : -1;
    out->ai_rules = 0;
    if (s_rules) out->ai_rules = s_rules(out);
    return 1;
}

/* a participant whose asset is not found (the lookups are off while an asset reload holds) may be a human: the
   multiplayer refusals must not read it as none */
int hlib_human_count(void) {
    int humans = 0, unreadable = 0, n = hlib_participant_count(NULL);
    char *m = (char *)hlib_participant_manager(), *b = m ? *(char **)(m + T_OFF_PM_LIST) : NULL, *e = m ? *(char **)(m + T_OFF_PM_LIST + 8) : NULL;
    int broken = (b || e) && !n && b != e; /* a list there whose bounds make no sense */
    HlibParticipant p;
    for (int i = 0; i < n; i++) {
        if (!hlib_participant_info(NULL, i, &p) || (p.kind < 0 && !hlib_asset(p.guid))) unreadable++;
        else humans += p.kind == HLIB_PK_HUMAN;
    }
    return hlib_human_tally(broken, humans, unreadable);
}

uint32_t hlib_current_participant(void) {
    char *block = hlib_tls_block();
    return block ? *(uint32_t *)(block + T_TLS_PARTICIPANT) : 0;
}

uint32_t hlib_set_participant(uint32_t p) {
    char *block = hlib_tls_block();
    if (!block) return 0;
    uint32_t old = *(uint32_t *)(block + T_TLS_PARTICIPANT);
    *(uint32_t *)(block + T_TLS_PARTICIPANT) = p;
    return old;
}

uint32_t hlib_lead_participant(void) {
    HlibParticipant p;
    for (int i = 0; i < hlib_participant_count(NULL); i++)
        if (hlib_participant_info(NULL, i, &p) && p.kind == HLIB_PK_HUMAN) return p.guid;
    return 0;
}

int hlib_lead_peer(void) {
    uint32_t me = hlib_local_participant();
    return me && me == hlib_lead_participant();
}
