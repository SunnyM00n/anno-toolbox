/* The second-instance decision (instance_logic.h). */
#include "instance_logic.h"
#include <stdio.h>

int ins_is_second(InsOpenFn open, const char *name) {
    if (!open || !name || !name[0]) return 0;
    return open(name) != 0;
}

int ins_line(char *out, int cap, unsigned pid) {
    if (!out || cap < 1) return 0;
    int n = snprintf(out, (size_t)cap,
                     "second instance (process %u): another game process is running; nothing was written or recovered\r\n",
                     pid);
    if (n < 0) n = 0;
    return n >= cap ? cap - 1 : n;
}
