/* A read of memory that may not be there (guardedread.h): VirtualQuery first, then a copy under __try. */
#include "guardedread.h"
#include "faultfilter_logic.h"
#include <string.h>
#include <windows.h>

#define READABLE                                                                                                     \
    (PAGE_READONLY | PAGE_READWRITE | PAGE_WRITECOPY | PAGE_EXECUTE_READ | PAGE_EXECUTE_READWRITE |                    \
     PAGE_EXECUTE_WRITECOPY)

static int is_readable(const unsigned char *at, size_t n) {
    const unsigned char *end = at + n;
    if (end < at) return 0;
    while (at < end) {
        MEMORY_BASIC_INFORMATION m;
        if (!VirtualQuery(at, &m, sizeof(m))) return 0;
        /* a guard page must not be touched: the first touch removes it, and the stack it guards crashes later */
        if (m.State != MEM_COMMIT || (m.Protect & (PAGE_GUARD | PAGE_NOACCESS)) || !(m.Protect & READABLE)) return 0;
        at = (const unsigned char *)m.BaseAddress + m.RegionSize;
    }
    return 1;
}

int hlib_read_guarded(void *dst, const void *src, size_t n) {
    if (!is_readable((const unsigned char *)src, n)) return 0;
    __try {
        memcpy(dst, src, n);
        return 1;
    } __except (hlib_fault_verdict(GetExceptionCode())) { /* unmapped between the question and the copy */
        return 0;
    }
}
