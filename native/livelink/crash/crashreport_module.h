/* What the crash report's engine files share (mod_crashreport.c, crashreport_hang.c, crashreport_progress.c): the
   writer's buffers and sections, the module list, the unwinder, and the progress record that the UI frame fills and
   the stall watch reads. */
#ifndef CRASHREPORT_MODULE_H
#define CRASHREPORT_MODULE_H

#include "crashreport_logic.h"

#include <windows.h>

#define CRM_FRAMES 64
#define CRM_SCAN 32

extern CrModule crm_modules[];
extern int crm_module_count;
extern DWORD crm_writer_thread;

void crm_gather_modules(void); /* the loader's list walked without its lock */
/* The function table entry of pc and its image's base; the crash path asks Windows, the hang report the images. */
typedef PRUNTIME_FUNCTION (*CrmLookupFn)(DWORD64 pc, DWORD64 *base);
/* the frames from c (unwound in place), CRM_FRAMES at most; why the walk ended */
const char *crm_walk(CONTEXT *c, CrmLookupFn lookup, uint64_t *frames, int *count);
/* the stack words from rsp up to stack_high (0: unknown) that point after a call in a module, CRM_SCAN at most */
int crm_scan(ULONG_PTR rsp, ULONG_PTR stack_high, uint64_t *found, uint64_t *found_at);

/* the report's file and its sections: each section scrubbed and written at once */
/* log/<kind>-<date>-<time>.txt, -2 .. -9 in one second; name (may be 0) gets the file's name without its folder */
HANDLE crm_open_report(const char *kind, char *name, int cap);
void crm_text_begin(CrBuf *b);
void crm_flush(HANDLE h, CrBuf *b);
typedef void (*CrmSection)(CrBuf *b);
void crm_section(HANDLE h, CrBuf *b, CrmSection fn, const char *name);
void crm_builds_section(CrBuf *b);
void crm_state_section(CrBuf *b);
void crm_log_section(CrBuf *b);
int crm_thread_name(HANDLE thread, char *out, int cap); /* its description; uses the heap */

/* The start's progress as the UI frame saw it (crashreport_progress.c writes, the writer's thread reads): a state's
   name is written before its flag. */
#define CRM_STATE_NAME 48
typedef struct {
    volatile LONG on; /* the frame observer is in place */
    volatile LONG64 frames;
    volatile LONG last_id; /* the state entered last, -1 none */
    volatile LONG64 last_ms;
    volatile LONG title_reached;
    volatile LONG active[CR_UI_WORDS]; /* the states active at the last frame */
    volatile LONG named[CR_UI_STATES];
    char names[CR_UI_STATES][CRM_STATE_NAME];
} CrmProgress;
extern CrmProgress crm_progress;

void crm_hang_tick(void);       /* the writer's thread, once a second: the stall watch and the start lines */
void crm_progress_install(void); /* the module's install: the UI frame's listener */

#endif
