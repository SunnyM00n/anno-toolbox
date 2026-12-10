/* Host test of the unit list's walk (unitwalk_logic.c) on a unit system laid out as build117.h says. build.cmd
   test. */
#include "hlib.h"
#include "build117.h"
#include <string.h>
#include "hosttest.h"

int main(void) {
    static unsigned char entries[3 * T_UNITSYS_ENTRY], sys[T_OFF_UNITSYS_END + sizeof(void *)];
    static const char unit_a[] = "a", unit_c[] = "c";
    const void *a = unit_a, *c = unit_c;
    memcpy(entries + T_OFF_UNITSYS_UNIT, &a, sizeof(a));
    memcpy(entries + 2 * T_UNITSYS_ENTRY + T_OFF_UNITSYS_UNIT, &c, sizeof(c));
    const unsigned char *b = entries, *e = entries + sizeof(entries);
    memcpy(sys + T_OFF_UNITSYS_BEGIN, &b, sizeof(b));
    memcpy(sys + T_OFF_UNITSYS_END, &e, sizeof(e));
    HlibUnits u = hlib_units_of(sys, 100);
    CHECK(u.n == 3 && hlib_unit_at(u, 0) == unit_a && !hlib_unit_at(u, 1) && hlib_unit_at(u, 2) == unit_c);
    CHECK(hlib_units_of(sys, 2).n == 2); /* the caller's cap */
    e = entries - T_UNITSYS_ENTRY;       /* bounds the wrong way round: no unit */
    memcpy(sys + T_OFF_UNITSYS_END, &e, sizeof(e));
    CHECK(hlib_units_of(sys, 100).n == 0);
    b = NULL;
    memcpy(sys + T_OFF_UNITSYS_BEGIN, &b, sizeof(b));
    CHECK(hlib_units_of(sys, 100).n == 0);
    HOSTTEST_END("unitwalk_test");
}
