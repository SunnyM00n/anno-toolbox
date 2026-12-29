/* The crash report's pure part (mod_crashreport.c is the engine side): the bounded text writer, the exception names,
   the privacy scrub, the module lookup, the log ring, the loader's mod list, the notes and the report's first
   sections from the facts the engine side gathered; the hang report's stall decision, function lookup, state changes
   and sections. No heap, no lock, no engine call: all of it runs on the crash path or beside a suspended thread.
   Host-tested by crashreport_test.c. */
#ifndef CRASHREPORT_LOGIC_H
#define CRASHREPORT_LOGIC_H

#include <stdint.h>

#define CR_REPORT_VERSION 1
#define CR_LOG_LINES 200 /* [I] the helper-library.log lines a report carries: about the last minute of a busy start */

/* Exception codes the collector names or sorts (Windows' own values). */
#define CR_EXC_ACCESS_VIOLATION 0xC0000005u
#define CR_EXC_IN_PAGE_ERROR 0xC0000006u
#define CR_EXC_ILLEGAL_INSTRUCTION 0xC000001Du
#define CR_EXC_INT_DIVIDE_BY_ZERO 0xC0000094u
#define CR_EXC_INT_OVERFLOW 0xC0000095u
#define CR_EXC_PRIVILEGED_INSTRUCTION 0xC0000096u
#define CR_EXC_STACK_OVERFLOW 0xC00000FDu
#define CR_EXC_HEAP_CORRUPTION 0xC0000374u
#define CR_EXC_STACK_BUFFER_OVERRUN 0xC0000409u
#define CR_EXC_BREAKPOINT 0x80000003u
#define CR_EXC_CPP 0xE06D7363u
#define CR_EXC_DEBUG_PRINT 0x40010006u
#define CR_EXC_DEBUG_PRINT_WIDE 0x4001000Au
#define CR_EXC_THREAD_NAME 0x406D1388u

const char *cr_exception_name(uint32_t code); /* "access violation", ... ; "" for a code without a name here */
/* A fault that ends the game when nothing handles it: what the warm-switch watch writes at first chance. */
int cr_fatal_code(uint32_t code);
/* The two codes the game's own reporter takes at first chance too (it ends the game on them before any filter runs):
   a stack overflow and a heap corruption. */
int cr_vectored_code(uint32_t code);
/* Whether the 7 bytes before a stack word are a call that returns to it (e8 rel32, ff 15 / ff 90-97 disp32, ff 50-57
   disp8, ff d0-d7 with or without a REX prefix): the stack scan's test for a return address. */
int cr_after_call(const unsigned char before[7]);

/* The top-level filters ours replaced, the oldest first (the game's reporter, then any set after it). Ours calls the
   newest; a filter that calls back the one it replaced (ours) gets the one before it, as without the library. prev is
   the filter that stood when ours went first again: none empties the list, a listed one was put back and ends the list,
   any other is added (the newest replaces the last when the list is full). The new count. */
int cr_links_take(const void **links, int n, int cap, const void *prev);

/* The bounded writer: every put is cut at the end of the buffer, never past it; cut says text was lost. */
typedef struct {
    char *p;
    int cap, len, cut;
} CrBuf;
void cr_buf_init(CrBuf *b, char *p, int cap);
void cr_str(CrBuf *b, const char *s);
void cr_strn(CrBuf *b, const char *s, int n);
void cr_dec(CrBuf *b, long long v);
void cr_hex(CrBuf *b, uint64_t v, int digits); /* "0x" and at least digits hex digits, upper case */
void cr_key(CrBuf *b, const char *key);        /* "key: " */
void cr_end_line(CrBuf *b);                    /* "\r\n", the log's line end */

/* The privacy scrub: every user profile folder becomes %USERPROFILE%, a user name <user>, a machine name <machine> (a
   name only where it stands as a word), and under an accounts folder the account's folder <account> and the profile's
   folder after it <profile>. Slashes of both kinds and the letter case are alike. */
#define CR_SCRUB_TEXT 260
#define CR_SCRUB_SLOTS 4
enum { CR_SCRUB_PROFILE, CR_SCRUB_USER, CR_SCRUB_MACHINE, CR_SCRUB_KINDS };
typedef struct {
    char text[CR_SCRUB_KINDS][CR_SCRUB_SLOTS][CR_SCRUB_TEXT];
} CrPrivacy;
int cr_privacy_add(CrPrivacy *p, int kind, const char *text); /* 1 kept; a name shorter than 2 letters is not */
void cr_scrub(const CrPrivacy *p, const char *in, int n, CrBuf *out);

/* The modules of the process as the engine side found them, and where an address lies among them. */
#define CR_MODULE_NAME 64
typedef struct {
    uint64_t base;
    uint32_t size, stamp;
    char name[CR_MODULE_NAME]; /* the file name alone, never its folder */
} CrModule;
int cr_module_of(const CrModule *m, int n, uint64_t addr); /* its index, -1 when none holds it */
void cr_where(CrBuf *b, const CrModule *m, int n, uint64_t addr); /* "Anno117.exe+0x4D95278", else the address */

/* The log ring: the last lines of helper-library.log in memory, filled by every log line and read on the crash path.
   Writers reserve their bytes with one atomic add; a reader takes whole lines from the end. */
#define CR_RING_BYTES (64 * 1024)
typedef struct {
    volatile long long head; /* bytes ever written */
    char data[CR_RING_BYTES];
} CrRing;
void cr_ring_put(CrRing *r, const char *s, int n);
int cr_ring_tail(const CrRing *r, int lines, CrBuf *out); /* the last lines (oldest first), how many */

/* The mods the loader enabled at its last pass, from mods/mod-loader.log: "id@version" per line; how many. */
int cr_loader_mods(const char *log, int n, CrBuf *out);

/* Notes other parts leave for the next report: the edition's start mode, the branch, a census diff. A key's text is replaced
   whole; the reader takes what stands (a note changed during a crash may read cut, never past its slot). */
#define CR_NOTES 12
#define CR_NOTE_KEY 32
#define CR_NOTE_TEXT 2048
typedef struct {
    char key[CR_NOTE_KEY];
    char text[CR_NOTE_TEXT];
} CrNote;
int cr_note_set(CrNote *notes, int n, const char *key, const char *text); /* 1 kept, 0 every slot holds another key */
void cr_notes_put(const CrNote *notes, int n, CrBuf *out);

/* What the engine side gathered about one exception; the report's first sections are written from it. */
enum { CR_KIND_UNHANDLED = 1, CR_KIND_FIRST_CHANCE, CR_KIND_VECTORED };
#define CR_REGISTERS 18
extern const char *const g_cr_register_names[CR_REGISTERS]; /* rax .. r15, rip, eflags */
typedef struct {
    int kind;
    char time[24]; /* "2026-11-26 21:37:24", local time */
    uint32_t code, flags;
    uint64_t address;
    int params;
    uint64_t param[4];
    uint64_t registers[CR_REGISTERS];
    uint32_t thread_id;
    const uint64_t *frames; /* the unwound return addresses, the faulting one first */
    int frame_count;
    const char *walk_end; /* why the walk ended */
    const uint64_t *scan; /* stack words that point after a call in a module: candidates the walk could not reach */
    const uint64_t *scan_at; /* their offsets from the stack pointer */
    int scan_count;
    const CrModule *modules;
    int module_count;
    const char *step; /* the warm-switch step running on this thread, "" none */
} CrFacts;
void cr_report_head(CrBuf *b, const CrFacts *f); /* the header, the statement of what the file holds, exception to scan */
const char *cr_kind_name(int kind);
/* The file's name in the log folder: <kind>-2026-11-26-21-37-24.txt, kind "crash" or "hang" (the game log's way of
   writing a time). */
void cr_file_name(const char *kind, int year, int month, int day, int hour, int minute, int second, char *out, int cap);
void cr_time_text(int year, int month, int day, int hour, int minute, int second, char *out, int cap); /* "2026-11-26 21:37:24" */

/* The function table entry of an image's exception directory that holds rva: entries are (begin, end, unwind) rva
   triples sorted by begin, as the linker writes them. Its index, -1 when none holds it. The hang report's lookup,
   which takes no lock. */
int cr_function_at(const uint32_t *entries, int count, uint32_t rva);

/* The stall watch: fed once a second with the UI frame's last beat (0 never). */
#define CR_HANG_REPORTS 4 /* [I] the hang reports one start writes at most */
enum { CR_STALL_NONE, CR_STALL_REPORT, CR_STALL_SEEN, CR_STALL_ENDED };
typedef struct {
    uint64_t stalled_at; /* the last beat before the stall, 0 none */
    int stalled, reports;
} CrStall;
/* CR_STALL_REPORT: a new stall, write its report; CR_STALL_SEEN: a new stall past the cap; CR_STALL_ENDED: a beat came
   after the stall (stalled_at still says when the stall began); otherwise CR_STALL_NONE. limit_ms 0: never a stall. */
int cr_stall_step(CrStall *s, uint64_t now_ms, uint64_t last_ms, uint64_t limit_ms);
/* 1 when a periodic line is due (the first call too) and next_ms moved on by period_ms */
int cr_due(uint64_t *next_ms, uint64_t now_ms, uint64_t period_ms);

/* The UI states seen active, as a bit per state id: the changes from before to now in id order. */
#define CR_UI_STATES 256 /* [I] above the game's state ids (160 on build 388925432) */
#define CR_UI_WORDS (CR_UI_STATES / 32)
typedef struct {
    int id, entered; /* entered 1, left 0 */
} CrStateChange;
int cr_states_diff(const uint32_t *before, const uint32_t *now, CrStateChange *out, int cap); /* how many */

/* What the stall watch gathered for a hang report's first sections. */
typedef struct {
    const char *name;
    uint64_t last_ms; /* 0 never */
    uint32_t thread;
    int observed; /* 0: no source in place, the beat cannot come */
} CrBeat;
#define CR_ACTIVE_TEXT 1024
typedef struct {
    char time[24];
    uint64_t now_ms, limit_ms;
    int number;
    const CrBeat *beats;
    int beat_count;
    long long frames;
    const char *last_state; /* "" none */
    int last_state_id;
    uint64_t last_state_ms;
    int title_reached;
    const char *active; /* the states active at the last frame, "Game (44), EpilepsyWarning (12)" */
} CrHangFacts;
void cr_hang_head(CrBuf *b, const CrHangFacts *f);
/* [script lock]: the script engine's recursive lock as read (owner thread id and depth), before the thread list: a thread
   that left script code with a level held is named by it. readable 0: the lock could not be read. */
void cr_script_lock_put(CrBuf *b, int readable, uint32_t owner, int depth); /* the header, what the file holds, [hang] */

/* One thread of a hang report. */
enum { CR_THREAD_WALKED, CR_THREAD_EXITED, CR_THREAD_UNREAD, CR_THREAD_WRITER };
typedef struct {
    uint32_t id;
    const char *role, *name; /* "" none */
    int state;
    const uint64_t *frames;
    int frame_count;
    const char *walk_end;
    const uint64_t *scan, *scan_at;
    int scan_count;
    const CrModule *modules;
    int module_count;
} CrThreadFacts;
void cr_thread_put(CrBuf *b, const CrThreadFacts *t); /* its [thread] section */

#endif
