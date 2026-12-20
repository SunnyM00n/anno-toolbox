/* The one checked reader of the engine's strings (an MSVC std::string or std::wstring), pure: the caller gives the
   layout from build117.h. Start at hlib_estr_data; enginestr_test.c covers it. */
#ifndef HLIB_ENGINESTR_LOGIC_H
#define HLIB_ENGINESTR_LOGIC_H

#include <stddef.h>

typedef struct {
    size_t size_offset, capacity_offset;
    size_t inline_capacity; /* units kept inside the object; a larger capacity means the object holds a pointer */
} HlibEStrLayout;

/* the two layouts' initializers, from build117.h where they are used */
#define HLIB_ESTR_NARROW {T_STD_STR_SIZE, T_STD_STR_CAP, T_STD_STR_INLINE}
#define HLIB_ESTR_WIDE {T_STD_STR_SIZE, T_STD_STR_CAP, T_STD_WSTR_INLINE}

#define HLIB_ESTR_MAX 0x100000 /* [I] no string the library reads is near this many units: a larger one is garbage */

/* The characters of the string at s and its length in units; NULL when s is NULL, the length is over max or over the
   capacity, the capacity is over HLIB_ESTR_MAX or the pointer is NULL. The caller still guards the memory access. */
const void *hlib_estr_data(const void *s, const HlibEStrLayout *layout, size_t max, size_t *len);

/* A narrow string copied into out, cut at cap - 1 and always terminated; the length, 0 when refused */
int hlib_estr_copy(const void *s, const HlibEStrLayout *layout, char *out, int cap);

#endif
