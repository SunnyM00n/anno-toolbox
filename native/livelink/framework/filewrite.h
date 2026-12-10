/* A file replaced whole: a temporary file beside it is written, then moved over it. Start at hlib_replace_file;
   filewrite_test.c covers it. */
#ifndef HLIB_FILEWRITE_H
#define HLIB_FILEWRITE_H

#include <stddef.h>
#include <windows.h>

#define HLIB_WRITE_FLUSH 1u   /* the data is on the disk before the move (FlushFileBuffers) */
#define HLIB_WRITE_THROUGH 2u /* the move is on the disk when it returns */
#define HLIB_WRITE_DURABLE (HLIB_WRITE_FLUSH | HLIB_WRITE_THROUGH)
#define HLIB_WRITE_SUFFIX ".hltmp" /* the temporary file: the target's path with this appended */

/* 1 written whole and moved over path; 0 with the Windows error in *error (may be NULL), the old file as it was and
   no temporary file left. A path whose temporary name would not fit MAX_PATH is refused, never cut. */
int hlib_replace_file(const char *path, const void *data, size_t len, unsigned flags, DWORD *error);
int hlib_replace_file_w(const wchar_t *path, const void *data, size_t len, unsigned flags, DWORD *error);

#endif
