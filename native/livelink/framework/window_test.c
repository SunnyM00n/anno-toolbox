/* Host test of the game window's pick (window_logic.c): the first visible top window without an owner and with a
   title, the largest visible one, and none among hidden ones. Run by `core\build.cmd test`. */
#include <stdio.h>
#include "window_logic.h"
#include "hosttest.h"

int main(void) {
    /* a hidden one, an untitled helper, an owned dialog, the game, a larger hidden one, a larger visible tool window */
    GwWindow w[] = {
        {0, 0, 0, 3840, 2160}, {1, 0, 0, 1, 1}, {1, 1, 1, 400, 300}, {1, 0, 1, 1920, 1080}, {0, 0, 1, 5000, 5000},
        {1, 0, 0, 1920, 1080},
    };
    CHECK(gw_pick(w, 6, 0) == 3);  /* titled: not the hidden, untitled or owned ones */
    CHECK(gw_pick(w, 6, 1) == 3);  /* largest: the hidden one never counts, the first of equal sizes wins */
    CHECK(gw_pick(w, 3, 0) == -1); /* no titled window without an owner */
    CHECK(gw_pick(w, 3, 1) == 2);  /* largest of the visible ones, an owned one too */
    CHECK(gw_pick(w, 1, 1) == -1 && gw_pick(w, 0, 0) == -1);
    HOSTTEST_END("window_test");
}
