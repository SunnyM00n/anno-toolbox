/* The game window's pick, pure part (window.c): which of the process's top windows is the game's, by what a caller
   needs. No engine or window call; window_test.c covers it. */
#ifndef HLIB_WINDOW_LOGIC_H
#define HLIB_WINDOW_LOGIC_H

/* one top window of this process, as window.c read it */
typedef struct {
    int visible;
    int owned;  /* it has an owner (a dialog or a tool window of another one) */
    int titled; /* its title is not empty */
    long width, height; /* the client area, 0 when not read */
} GwWindow;

/* the index of the game's window among n, -1 none: the first visible one without an owner and with a title, or with
   largest the visible one with the largest client area (the first of equal ones) */
int gw_pick(const GwWindow *w, int n, int largest);

#endif
