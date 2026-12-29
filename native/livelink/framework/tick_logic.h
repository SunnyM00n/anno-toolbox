/* The game step runs once per simulation step, whichever of its two carriers gets there first (the meta step before the
   post-session step proves live, then the first session's post-session step): the step's time is remembered when it
   ran. Pure; framework_test.c covers it. */
#ifndef HLIB_TICK_LOGIC_H
#define HLIB_TICK_LOGIC_H

typedef struct {
    long long last; /* the step time (ms) the game step last ran for */
    int ran;
} HlibStepMark;

/* 1 when the game step is due for the step at time_ms and is marked as run; 0 when it already ran for this step. An
   unknown time (negative) cannot be told apart, so it runs. */
static __inline int hlib_step_claim(HlibStepMark *m, long long time_ms) {
    if (time_ms >= 0 && m->ran && m->last == time_ms) return 0;
    m->ran = time_ms >= 0;
    m->last = time_ms;
    return 1;
}

/* forgotten: no session is live, or a save is read: the game that follows starts its steps afresh, so a reload of the same
   save (the same step time) is not taken for a step that already ran */
static __inline void hlib_step_reset(HlibStepMark *m) {
    m->ran = 0;
    m->last = 0;
}

#endif
