/* The engine string reads, checked against length and capacity (enginestr_logic.h). Start at hlib_estr_data;
   enginestr_test.c covers it. */
#include "enginestr_logic.h"
#include <stdint.h>
#include <string.h>

const void *hlib_estr_data(const void *s, const HlibEStrLayout *layout, size_t max, size_t *len) {
    const unsigned char *object = (const unsigned char *)s;
    uint64_t size, capacity;
    const void *data = s;
    *len = 0;
    if (!object) return NULL;
    memcpy(&size, object + layout->size_offset, sizeof(size));
    memcpy(&capacity, object + layout->capacity_offset, sizeof(capacity));
    if (size > capacity || capacity > HLIB_ESTR_MAX || size > max) return NULL;
    if (capacity > layout->inline_capacity) memcpy(&data, object, sizeof(data));
    if (!data) return NULL;
    *len = (size_t)size;
    return data;
}

int hlib_estr_copy(const void *s, const HlibEStrLayout *layout, char *out, int cap) {
    size_t len;
    const char *data;
    if (cap < 1) return 0;
    data = (const char *)hlib_estr_data(s, layout, HLIB_ESTR_MAX, &len);
    int n = !data ? 0 : len < (size_t)cap - 1 ? (int)len : cap - 1;
    if (n) memcpy(out, data, (size_t)n);
    out[n] = 0;
    return n;
}
