/* The numbers of the one game build the library supports (Anno 117: Pax Romana, update 3.0.2, an executable
   of 391198200 bytes): the build guard, each target's offset and opening bytes, the data offsets, the
   layout offsets, table slots, record sizes and engine values the library reads. On any other build the
   guard does not match and the library installs nothing. */
#ifndef HLIB_BUILD117_H
#define HLIB_BUILD117_H
#ifndef T_BUILD_FILESIZE
#define T_BUILD_FILESIZE 391198200ULL
#define T_BUILD_TIMESTAMP 0x6B0E35C3u
#define T_BUILD_SIZEOFIMAGE 0x1773a000u
#endif
#include "build117_numbers.h"
#include "build117_ui.h"
#endif
#if defined(HLIB_TARGETS_H) && !defined(HLIB_BUILD117_TABLE)
#define HLIB_BUILD117_TABLE
#include "build117_rows.h"
#endif
