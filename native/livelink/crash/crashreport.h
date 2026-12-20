/* The crash report's services for the other parts of the helper library (mod_crashreport.c, switch crash_report). A
   warm-switch step names itself while it runs: a report written meanwhile names it, and a fault inside it is written
   at first chance (once per step), even when a guard catches it. A note is a key's text the next report carries (the
   branch, a census diff), replaced whole by the next note of that key. The three work with the module off too, and
   cost a copy. */
#ifndef HLIB_CRASHREPORT_H
#define HLIB_CRASHREPORT_H

void cr_step(const char *step);
void cr_step_done(void);
void cr_note(const char *key, const char *text);
/* The report started without the module record (the host test's way in; the module's install calls it): wait_ms is
   how long a faulting thread waits for its report. 1 when it runs. */
int cr_report_start(unsigned long wait_ms);
/* The stall watch's limit (crashreport_hang.c): a UI frame missing this long writes a hang report; 0 none. Set
   before the start; the host test's way in too. */
void cr_hang_limit(unsigned long limit_ms);
/* What the start lines ask of the UI's states (crashreport_progress.c): the crash report sits below the unit that
   knows them, so the edition hands it in, before the module's install. Without it there are no start lines. */
typedef struct {
    void *(*state)(void *ctrl, int id);
    int (*active)(void *state);
    const char *(*name)(void *state);
    int (*scene_ready)(void *state);
} CrUiStates;
void cr_ui_states(const CrUiStates *ui);

#endif
