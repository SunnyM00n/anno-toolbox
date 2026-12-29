/* The two walks of an upkeep call over its components (util.h hlib_call_turns, hlib_call_next): every object decides
   its island's turn, then the objects of the islands that took it are visited. Start at hlib_call_turns. */
#include "hlib.h"
#include "util.h"

int hlib_call_turns(HlibCallAreas *due, HlibAreaClocks *clk, void *const *comps, int n, int sid, long long now, long long period) {
    int took = 0;
    for (int i = 0; i < n; i++) {
        void *obj = hlib_comp_object((char *)comps[i]);
        int area = hlib_session_area(obj, sid);
        if (obj && area) took |= hlib_call_due(due, clk, area, now, period);
    }
    return took;
}

void *hlib_call_next(void *const *comps, int n, int *i, int sid, const HlibCallAreas *due, int *area) {
    while (*i < n) {
        void *obj = hlib_comp_object((char *)comps[(*i)++]);
        int a = hlib_session_area(obj, sid);
        if (obj && a && hlib_call_took(due, a, NULL)) return *area = a, obj;
    }
    return NULL;
}