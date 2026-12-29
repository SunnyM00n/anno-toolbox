/* Part of targets.h: the row type of the target table. */
#ifndef HLIB_TARGET_ROW_H
#define HLIB_TARGET_ROW_H

#include <stdint.h>

typedef struct {
    uint32_t rva;
    uint8_t  verify_len;
    uint8_t  is_entry_hook;
    uint8_t  verify[24];
    uint8_t  call_off;
} HlibTarget;

#endif
