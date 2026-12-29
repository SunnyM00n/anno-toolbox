/* Whether this process is a second instance of the game (the single-instance mutex is already held by a running
   one), and the line it logs then. No engine call; instance_test.c covers it. The attach in proxy.c uses it: a second
   instance writes and recovers nothing, since it shares its files with the running game. */
#ifndef HLIB_INSTANCE_LOGIC_H
#define HLIB_INSTANCE_LOGIC_H

/* open: 1 when a named mutex of that name can be opened (it exists), else 0 */
typedef int (*InsOpenFn)(const char *name);

/* 1 when another game process holds the mutex `name`; 0 for no name (the game has no such guard) or no mutex */
int ins_is_second(InsOpenFn open, const char *name);

/* The one line a second instance writes (no time stamp: the writer adds none); returns its length, never past cap-1 */
int ins_line(char *out, int cap, unsigned pid);

#endif
