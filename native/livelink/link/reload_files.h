/* The live reload's files (reload_files.c): the loader's log as UTF-8, and an enabled mod's files read through the
   wide file calls, since its folder may hold letters the ANSI code page lacks. */
#ifndef RELOAD_FILES_H
#define RELOAD_FILES_H

#include "reload_logic.h"

/* The loader's log as UTF-8, to be freed; NULL when it cannot be made. As it is with a byte order mark (left out) or
   when its whole lines read as UTF-8, else translated from the code page ansi. *how says which. */
char *rl_log_utf8(const char *log, size_t len, unsigned ansi, const char **how);

/* folder is UTF-8 (as rl_log_utf8 gives the log's), rel a path below it */
int rl_accepting(long on, long lock_dead); /* the module takes a request: on, and its lock not dead */
int rl_file_ok(const char *folder, const char *rel);                    /* there, a file and not empty */
char *rl_file_text(const char *folder, const char *rel, size_t *len);   /* its bytes, NUL-terminated, to be freed */
void rl_walk(RLSnap *s, int mod, const char *folder);                   /* every file below it into the scan */

#endif
