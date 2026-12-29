/* Host test of the upkeep call's two walks (callturns.c): the turn each island decides once, the objects of the
   islands that took it, and an object of another session or without an area left out. build.cmd test. */
#include "hlib.h"
#include "util.h"
#include "hosttest.h"

/* a component is a pointer to its object's area word here: 0 = no object, else the area id */
void *hlib_comp_object(const void *comp) { return *(const int *)comp ? (void *)comp : NULL; }
int hlib_session_area(const void *obj, int sid) {
    int area = obj ? *(const int *)obj : 0;
    return area > 0 && (area & 0x3f) == sid ? area : 0;
}

int main(void) {
    int none = 0, a1 = 0x2041, a1b = 0x2041, a2 = 0x2081, other = 0x2042; /* sessions 1, 1, 1 (island 2), 2 */
    void *comps[5] = {&a1, &none, &other, &a2, &a1b};
    HlibAreaClocks clk = {0};
    HlibCallAreas due = {0};
    int i = 0, area = 0, seen[5], n = 0;
    void *obj;
    /* the first call: both islands of session 1 take their first turn (the object of session 2 decides nothing) */
    CHECK(hlib_call_turns(&due, &clk, comps, 5, 1, 1000, 500) == 1 && due.n == 2);
    while ((obj = hlib_call_next(comps, 5, &i, 1, &due, &area)) != NULL) seen[n++] = area;
    CHECK(n == 3 && seen[0] == 0x2041 && seen[1] == 0x2081 && seen[2] == 0x2041);
    CHECK(hlib_call_next(comps, 5, &i, 1, &due, &area) == NULL);
    /* inside the period nothing is due: no walk takes an object */
    HlibCallAreas again = {0};
    i = 0;
    CHECK(hlib_call_turns(&again, &clk, comps, 5, 1, 1200, 500) == 0 && hlib_call_next(comps, 5, &i, 1, &again, &area) == NULL);
    /* the other session has its own island */
    HlibCallAreas two = {0};
    i = 0;
    CHECK(hlib_call_turns(&two, &clk, comps, 5, 2, 1200, 500) == 1 && hlib_call_next(comps, 5, &i, 2, &two, &area) == &other && area == 0x2042);
    HOSTTEST_END("callturns_test");
}