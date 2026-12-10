/* A session's unit list as the unit system keeps it (hlib.h), pure: the vector's bounds and one entry's unit.
   unitwalk_test.c covers it on memory laid out as build117.h says. Start at hlib_units_of. */
#include "hlib.h"
#include "build117.h"

HlibUnits hlib_units_of(const void *sys, int max) {
    const char *s = (const char *)sys;
    const char *b = *(const char *const *)(s + T_OFF_UNITSYS_BEGIN), *e = *(const char *const *)(s + T_OFF_UNITSYS_END);
    int n = b && e > b ? (int)((e - b) / T_UNITSYS_ENTRY) : 0;
    HlibUnits u = {b, n < max ? n : max};
    return u;
}

const char *hlib_unit_at(HlibUnits u, int i) {
    return *(const char *const *)(u.entries + (size_t)i * T_UNITSYS_ENTRY + T_OFF_UNITSYS_UNIT);
}
