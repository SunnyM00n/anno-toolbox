/* The crash report's pure part (crashreport_logic.h). Nothing here allocates, locks or calls the engine or Windows: it
   runs on the collector's thread while another thread of the game sits in an exception.
   Start at cr_stall_step and the cr_buf_* writer it uses. */
#include "crashreport_logic.h"

#include <intrin.h>
#include <string.h>

const char *const g_cr_register_names[CR_REGISTERS] = {"rax", "rbx", "rcx", "rdx", "rsi", "rdi", "rbp", "rsp", "r8",
                                                       "r9",  "r10", "r11", "r12", "r13", "r14", "r15", "rip", "eflags"};

static const struct {
    uint32_t code;
    const char *name;
} k_names[] = {
    {CR_EXC_ACCESS_VIOLATION, "access violation"},
    {CR_EXC_IN_PAGE_ERROR, "in-page error"},
    {CR_EXC_ILLEGAL_INSTRUCTION, "illegal instruction"},
    {CR_EXC_INT_DIVIDE_BY_ZERO, "integer divide by zero"},
    {CR_EXC_INT_OVERFLOW, "integer overflow"},
    {CR_EXC_PRIVILEGED_INSTRUCTION, "privileged instruction"},
    {CR_EXC_STACK_OVERFLOW, "stack overflow"},
    {CR_EXC_HEAP_CORRUPTION, "heap corruption"},
    {CR_EXC_STACK_BUFFER_OVERRUN, "stack buffer overrun"},
    {CR_EXC_BREAKPOINT, "breakpoint"},
    {CR_EXC_CPP, "C++ exception"},
};

const char *cr_exception_name(uint32_t code) {
    for (int i = 0; i < (int)(sizeof(k_names) / sizeof(k_names[0])); i++)
        if (k_names[i].code == code) return k_names[i].name;
    return "";
}

int cr_fatal_code(uint32_t code) {
    switch (code) {
    case CR_EXC_ACCESS_VIOLATION:
    case CR_EXC_IN_PAGE_ERROR:
    case CR_EXC_ILLEGAL_INSTRUCTION:
    case CR_EXC_INT_DIVIDE_BY_ZERO:
    case CR_EXC_PRIVILEGED_INSTRUCTION:
    case CR_EXC_STACK_OVERFLOW:
    case CR_EXC_HEAP_CORRUPTION:
        return 1;
    }
    return 0;
}

int cr_vectored_code(uint32_t code) { return code == CR_EXC_STACK_OVERFLOW || code == CR_EXC_HEAP_CORRUPTION; }

/* no_sanitize_address: the scan's bytes are a guarded probe of the code before a stack value, not an owned buffer */
__declspec(no_sanitize_address) int cr_after_call(const unsigned char before[7]) {
    const unsigned char *b = before; /* b[6] is the byte right before the return address */
    if (b[2] == 0xE8) return 1;                                         /* call rel32 */
    if (b[1] == 0xFF && (b[2] == 0x15 || (b[2] >= 0x90 && b[2] <= 0x97))) return 1; /* call [rip+d32], [reg+d32] */
    if (b[4] == 0xFF && b[5] >= 0x50 && b[5] <= 0x57) return 1;         /* call [reg+d8] */
    if (b[5] == 0xFF && b[6] >= 0xD0 && b[6] <= 0xD7) return 1;         /* call reg (a REX prefix before it or not) */
    if (b[4] == 0xFF && b[5] == 0x14) return 1;                         /* call [reg+reg*s] */
    return 0;
}

int cr_links_take(const void **links, int n, int cap, const void *prev) {
    if (!prev || cap < 1) return 0;
    for (int i = 0; i < n; i++)
        if (links[i] == prev) return i + 1;
    if (n >= cap) n = cap - 1;
    links[n] = prev;
    return n + 1;
}

void cr_buf_init(CrBuf *b, char *p, int cap) {
    b->p = p, b->cap = cap, b->len = 0, b->cut = 0;
    if (cap > 0) p[0] = 0;
}

void cr_strn(CrBuf *b, const char *s, int n) {
    for (int i = 0; i < n && s[i]; i++) {
        if (b->len + 1 >= b->cap) {
            b->cut = 1;
            break;
        }
        b->p[b->len++] = s[i];
    }
    if (b->cap > 0) b->p[b->len] = 0;
}

void cr_str(CrBuf *b, const char *s) { cr_strn(b, s ? s : "", 1 << 30); }

void cr_dec(CrBuf *b, long long v) {
    char digits[24];
    int n = 0;
    unsigned long long u = v < 0 ? 0ull - (unsigned long long)v : (unsigned long long)v;
    do digits[n++] = (char)('0' + u % 10);
    while ((u /= 10) && n < 22);
    if (v < 0) digits[n++] = '-';
    char out[24];
    for (int i = 0; i < n; i++) out[i] = digits[n - 1 - i];
    cr_strn(b, out, n);
}

void cr_hex(CrBuf *b, uint64_t v, int digits) {
    char out[20] = "0x";
    int n = 0;
    char tmp[16];
    do tmp[n++] = "0123456789ABCDEF"[v & 15];
    while ((v >>= 4) && n < 16);
    while (n < digits && n < 16) tmp[n++] = '0';
    for (int i = 0; i < n; i++) out[2 + i] = tmp[n - 1 - i];
    cr_strn(b, out, 2 + n);
}

void cr_key(CrBuf *b, const char *key) {
    cr_str(b, key);
    cr_str(b, ": ");
}

void cr_end_line(CrBuf *b) { cr_str(b, "\r\n"); }

void cr_script_lock_put(CrBuf *b, int readable, uint32_t owner, int depth) {
    cr_str(b, "\r\n[script lock]\r\n");
    if (!readable) {
        cr_str(b, "not readable in this build\r\n");
    } else if (depth <= 0 || owner == 0xFFFFFFFFu) {
        cr_str(b, "free (no owner, depth 0)\r\n");
    } else {
        cr_key(b, "owner thread"), cr_dec(b, owner), cr_end_line(b);
        cr_key(b, "depth"), cr_dec(b, depth), cr_end_line(b);
    }
}

/* the scrub */
static char lower(char c) { return c >= 'A' && c <= 'Z' ? (char)(c - 'A' + 'a') : c == '\\' ? '/' : c; }
static int is_word(char c) { return (c >= 'a' && c <= 'z') || (c >= 'A' && c <= 'Z') || (c >= '0' && c <= '9') || c == '_'; }
static int is_sep(char c) { return c == '/' || c == '\\'; }
static int ends_segment(char c) { return !c || is_sep(c) || c == '"' || c == '\'' || c == '\r' || c == '\n' || c == '|'; }

int cr_privacy_add(CrPrivacy *p, int kind, const char *text) {
    int n = text ? (int)strlen(text) : 0;
    while (n > 0 && is_sep(text[n - 1])) n--; /* a folder without its last slash */
    if (kind < 0 || kind >= CR_SCRUB_KINDS || n < 2 || n >= CR_SCRUB_TEXT) return 0;
    for (int i = 0; i < CR_SCRUB_SLOTS; i++) {
        char *slot = p->text[kind][i];
        if (slot[0] && (int)strlen(slot) == n && !_strnicmp(slot, text, (size_t)n)) return 1;
        if (!slot[0]) {
            memcpy(slot, text, (size_t)n);
            slot[n] = 0;
            return 1;
        }
    }
    return 0;
}

/* how long the match of word at s is (slashes and case alike), 0 none */
static int match_at(const char *s, int left, const char *word) {
    int n = (int)strlen(word);
    if (!n || n > left) return 0;
    for (int i = 0; i < n; i++)
        if (lower(s[i]) != lower(word[i])) return 0;
    return n;
}

/* the folder after an accounts folder and the one after that, each replaced; how many input bytes were read */
static int scrub_accounts(const char *s, int left, CrBuf *out) {
    static const char word[] = "accounts";
    int n = match_at(s, left, word), i;
    if (!n || n >= left || !is_sep(s[n])) return 0;
    cr_strn(out, s, n + 1);
    i = n + 1;
    if (i >= left || ends_segment(s[i])) return i;
    while (i < left && !ends_segment(s[i])) i++;
    cr_str(out, "<account>");
    if (i + 1 < left && is_sep(s[i]) && !ends_segment(s[i + 1])) {
        cr_strn(out, s + i, 1);
        i++;
        while (i < left && !ends_segment(s[i])) i++;
        cr_str(out, "<profile>");
    }
    return i;
}

void cr_scrub(const CrPrivacy *p, const char *in, int n, CrBuf *out) {
    static const char *const as[CR_SCRUB_KINDS] = {"%USERPROFILE%", "<user>", "<machine>"};
    for (int i = 0; i < n && in[i];) {
        int took = 0;
        char before = i ? in[i - 1] : 0;
        for (int kind = 0; kind < CR_SCRUB_KINDS && !took; kind++) {
            for (int k = 0; k < CR_SCRUB_SLOTS && !took; k++) {
                int m = match_at(in + i, n - i, p->text[kind][k]);
                if (!m) continue;
                if (kind != CR_SCRUB_PROFILE && (is_word(before) || (i + m < n && is_word(in[i + m])))) continue;
                cr_str(out, as[kind]);
                took = m;
            }
        }
        if (!took && !is_word(before)) took = scrub_accounts(in + i, n - i, out);
        if (!took) {
            cr_strn(out, in + i, 1);
            took = 1;
        }
        i += took;
    }
}

/* modules */
int cr_module_of(const CrModule *m, int n, uint64_t addr) {
    for (int i = 0; i < n; i++)
        if (addr >= m[i].base && addr - m[i].base < m[i].size) return i;
    return -1;
}

void cr_where(CrBuf *b, const CrModule *m, int n, uint64_t addr) {
    int i = cr_module_of(m, n, addr);
    if (i < 0) {
        cr_hex(b, addr, 16);
        return;
    }
    cr_str(b, m[i].name);
    cr_str(b, "+");
    cr_hex(b, addr - m[i].base, 1);
}

/* the log ring */
void cr_ring_put(CrRing *r, const char *s, int n) {
    if (n <= 0) return;
    if (n > CR_RING_BYTES / 4) s += n - CR_RING_BYTES / 4, n = CR_RING_BYTES / 4;
    long long at = _InterlockedExchangeAdd64((volatile long long *)&r->head, n);
    for (int i = 0; i < n; i++) r->data[(at + i) % CR_RING_BYTES] = s[i];
}

int cr_ring_tail(const CrRing *r, int lines, CrBuf *out) {
    long long head = r->head, start = head > CR_RING_BYTES ? head - CR_RING_BYTES : 0, b = head;
    int found = 0, count = 0;
    while (b > start) {
        if (r->data[(b - 1) % CR_RING_BYTES] == '\n') {
            if (found == lines) break;
            found++;
        }
        b--;
    }
    if (b == start && start > 0) /* the oldest line in the ring lost its beginning to the wrap: left out */
        while (b < head && r->data[b++ % CR_RING_BYTES] != '\n') {
        }
    for (long long i = b; i < head; i++) {
        char c = r->data[i % CR_RING_BYTES];
        if (c == '\n') count++;
        cr_strn(out, &c, 1);
    }
    if (head > b && r->data[(head - 1) % CR_RING_BYTES] != '\n') count++, cr_end_line(out);
    return count;
}

/* the loader's mods */
static const char *find_last(const char *text, int n, const char *needle) {
    int m = (int)strlen(needle);
    const char *found = NULL;
    for (int i = 0; i + m <= n; i++)
        if (!memcmp(text + i, needle, (size_t)m)) found = text + i;
    return found;
}

int cr_loader_mods(const char *log, int n, CrBuf *out) {
    static const char pass[] = "Search mods", enabled[] = "Enabled mod: ";
    const char *at = find_last(log, n, pass), *end = log + n;
    int count = 0;
    if (!at) at = log;
    while (at < end) {
        const char *eol = at;
        while (eol < end && *eol != '\n') eol++;
        int len = (int)(eol - at);
        const char *hit = NULL;
        for (int i = 0; i + (int)sizeof(enabled) - 1 <= len; i++)
            if (!memcmp(at + i, enabled, sizeof(enabled) - 1)) {
                hit = at + i + sizeof(enabled) - 1;
                break;
            }
        if (hit) {
            const char *open = NULL, *close = NULL;
            for (const char *c = hit; c < eol; c++) {
                if (*c == '(') open = c;
                if (*c == ')') close = c;
            }
            if (open && close > open + 1) {
                cr_strn(out, open + 1, (int)(close - open - 1));
            } else { /* no id: the folder's last part */
                const char *name = hit, *stop = eol;
                while (stop > hit && (stop[-1] == '\r' || stop[-1] == ' ')) stop--;
                for (const char *c = hit; c < stop; c++)
                    if (is_sep(*c)) name = c + 1;
                cr_strn(out, name, (int)(stop - name));
            }
            cr_end_line(out);
            count++;
        }
        at = eol < end ? eol + 1 : end;
    }
    return count;
}

/* notes */
int cr_note_set(CrNote *notes, int n, const char *key, const char *text) {
    int free_at = -1, k = (int)strlen(key);
    if (!k || k >= CR_NOTE_KEY) return 0;
    for (int i = 0; i < n; i++) {
        if (!strcmp(notes[i].key, key)) {
            free_at = i;
            break;
        }
        if (!notes[i].key[0] && free_at < 0) free_at = i;
    }
    if (free_at < 0) return 0;
    CrNote *at = &notes[free_at];
    int len = text ? (int)strlen(text) : 0;
    if (len >= CR_NOTE_TEXT) len = CR_NOTE_TEXT - 1;
    at->text[0] = 0; /* a reader meanwhile sees an empty note, not a mix of two */
    if (len) memcpy(at->text + 1, text + 1, (size_t)len - 1);
    at->text[len] = 0;
    if (!at->key[0]) memcpy(at->key, key, (size_t)k + 1);
    if (len) at->text[0] = text[0];
    return 1;
}

void cr_notes_put(const CrNote *notes, int n, CrBuf *out) {
    for (int i = 0; i < n; i++) {
        if (!notes[i].key[0]) continue;
        cr_key(out, notes[i].key);
        for (int j = 0; j < CR_NOTE_TEXT && notes[i].text[j]; j++) { /* a note of several lines keeps them, indented */
            char c = notes[i].text[j];
            if (c == '\n') {
                cr_str(out, "\r\n  ");
            } else if (c != '\r') {
                cr_strn(out, &c, 1);
            }
        }
        cr_end_line(out);
    }
}

/* the report's first sections */
const char *cr_kind_name(int kind) {
    switch (kind) {
    case CR_KIND_UNHANDLED:
        return "unhandled";
    case CR_KIND_FIRST_CHANCE:
        return "first chance in a warm-switch step";
    case CR_KIND_VECTORED:
        return "first chance, fatal";
    }
    return "unknown";
}

static const char k_holds[] =
    "This file holds: the exception and where it happened, the registers, the call stack as module and offset, the "
    "thread, the builds of the game and of the helper library, the library modules that were on, the notes the "
    "library kept and the last warm-switch step, the last 200 lines of helper-library.log and the enabled mods.\r\n"
    "It holds no copy of the game's memory. User, account, profile and machine names are replaced by %USERPROFILE%, <user>, "
    "<account>, <profile> and <machine>.\r\n"
    "Attach the file to a new issue as it is.\r\n";

static void access_line(CrBuf *b, const CrFacts *f) {
    if (f->code != CR_EXC_ACCESS_VIOLATION && f->code != CR_EXC_IN_PAGE_ERROR) return;
    if (f->params < 2) return;
    cr_key(b, "access");
    cr_str(b, f->param[0] == 1 ? "writing " : f->param[0] == 8 ? "executing " : "reading ");
    cr_hex(b, f->param[1], 16);
    cr_end_line(b);
}

static void exception_section(CrBuf *b, const CrFacts *f) {
    const char *name = cr_exception_name(f->code);
    cr_str(b, "\r\n[exception]\r\n");
    cr_key(b, "code");
    cr_hex(b, f->code, 8);
    if (*name) cr_str(b, " ("), cr_str(b, name), cr_str(b, ")");
    cr_end_line(b);
    cr_key(b, "flags");
    cr_hex(b, f->flags, 1);
    cr_end_line(b);
    cr_key(b, "address");
    cr_where(b, f->modules, f->module_count, f->address);
    cr_end_line(b);
    access_line(b, f);
    for (int i = 0; i < f->params && i < 4; i++) {
        cr_str(b, "param ");
        cr_dec(b, i);
        cr_str(b, ": ");
        cr_hex(b, f->param[i], 1);
        cr_end_line(b);
    }
}

static void frames_put(CrBuf *b, const CrModule *m, int n, const uint64_t *frames, int count, const char *walk_end) {
    for (int i = 0; i < count; i++) {
        cr_dec(b, i);
        cr_str(b, ": ");
        cr_where(b, m, n, frames[i]);
        cr_end_line(b);
    }
    cr_key(b, "walk");
    cr_str(b, walk_end ? walk_end : "-");
    cr_end_line(b);
}

static void scan_put(CrBuf *b, const CrModule *m, int n, const uint64_t *scan, const uint64_t *at, int count,
                     const char *lead) {
    for (int i = 0; i < count; i++) {
        cr_str(b, lead);
        cr_str(b, "rsp+");
        cr_hex(b, at[i], 1);
        cr_str(b, ": ");
        cr_where(b, m, n, scan[i]);
        cr_end_line(b);
    }
}

void cr_report_head(CrBuf *b, const CrFacts *f) {
    cr_str(b, "Anno 117 helper library crash report, version ");
    cr_dec(b, CR_REPORT_VERSION);
    cr_end_line(b);
    cr_str(b, k_holds);
    cr_str(b, "\r\n[report]\r\n");
    cr_key(b, "kind");
    cr_str(b, cr_kind_name(f->kind));
    cr_end_line(b);
    cr_key(b, "time");
    cr_str(b, f->time);
    cr_end_line(b);
    cr_key(b, "thread");
    cr_dec(b, f->thread_id);
    cr_end_line(b);
    if (f->step && f->step[0]) cr_key(b, "step"), cr_str(b, f->step), cr_end_line(b);
    exception_section(b, f);
    cr_str(b, "\r\n[registers]\r\n");
    for (int i = 0; i < CR_REGISTERS; i++) {
        cr_key(b, g_cr_register_names[i]);
        cr_hex(b, f->registers[i], 16);
        cr_end_line(b);
    }
    cr_str(b, "\r\n[stack]\r\n");
    frames_put(b, f->modules, f->module_count, f->frames, f->frame_count, f->walk_end);
    cr_str(b, "\r\n[stack scan]\r\n");
    scan_put(b, f->modules, f->module_count, f->scan, f->scan_at, f->scan_count, "");
}

static void two(CrBuf *b, int v) {
    char d[2] = {(char)('0' + (v / 10) % 10), (char)('0' + v % 10)};
    cr_strn(b, d, 2);
}

static void stamp(CrBuf *b, const int t[6], const char *seps) {
    cr_dec(b, t[0]);
    for (int i = 1; i < 6; i++) cr_strn(b, seps + i - 1, 1), two(b, t[i]);
}

void cr_file_name(const char *kind, int year, int month, int day, int hour, int minute, int second, char *out, int cap) {
    const int t[6] = {year, month, day, hour, minute, second};
    CrBuf b;
    cr_buf_init(&b, out, cap);
    cr_str(&b, kind);
    cr_str(&b, "-");
    stamp(&b, t, "-----");
    cr_str(&b, ".txt");
}

void cr_time_text(int year, int month, int day, int hour, int minute, int second, char *out, int cap) {
    const int t[6] = {year, month, day, hour, minute, second};
    CrBuf b;
    cr_buf_init(&b, out, cap);
    stamp(&b, t, "-- ::");
}

/* the hang report */

int cr_function_at(const uint32_t *entries, int count, uint32_t rva) {
    int lo = 0, hi = count - 1;
    while (lo <= hi) {
        int mid = lo + (hi - lo) / 2;
        const uint32_t *e = entries + 3 * mid;
        if (rva < e[0]) hi = mid - 1;
        else if (rva >= e[1]) lo = mid + 1;
        else return mid;
    }
    return -1;
}

int cr_stall_step(CrStall *s, uint64_t now_ms, uint64_t last_ms, uint64_t limit_ms) {
    if (s->stalled) {
        if (last_ms == s->stalled_at) return CR_STALL_NONE;
        s->stalled = 0;
        return CR_STALL_ENDED;
    }
    if (!limit_ms || !last_ms || now_ms < last_ms || now_ms - last_ms < limit_ms) return CR_STALL_NONE;
    s->stalled = 1;
    s->stalled_at = last_ms;
    if (s->reports >= CR_HANG_REPORTS) return CR_STALL_SEEN;
    s->reports++;
    return CR_STALL_REPORT;
}

int cr_due(uint64_t *next_ms, uint64_t now_ms, uint64_t period_ms) {
    if (*next_ms && now_ms < *next_ms) return 0;
    *next_ms = now_ms + period_ms;
    return 1;
}

int cr_states_diff(const uint32_t *before, const uint32_t *now, CrStateChange *out, int cap) {
    int n = 0;
    for (int w = 0; w < CR_UI_WORDS; w++) {
        uint32_t changed = before[w] ^ now[w];
        for (int bit = 0; changed && bit < 32; bit++, changed >>= 1) {
            if (!(changed & 1u) || n >= cap) continue;
            out[n].id = w * 32 + bit;
            out[n].entered = (now[w] >> bit) & 1u;
            n++;
        }
    }
    return n;
}

static void seconds_put(CrBuf *b, uint64_t ms) {
    cr_dec(b, (long long)(ms / 1000));
    cr_str(b, ".");
    cr_dec(b, (long long)(ms % 1000 / 100));
    cr_str(b, " s");
}

static const char k_hang_holds[] =
    "This file holds: how long the UI frame and the library's other heartbeats have been missing, the last UI states, "
    "every thread's call stack as module and offset (the UI, main, simulation and render threads first where the "
    "library knows them), the builds of the game and of the helper library, the library modules that were on and the "
    "last 200 lines of helper-library.log.\r\n"
    "It holds no copy of the game's memory. User, account, profile and machine names are replaced by %USERPROFILE%, <user>, "
    "<account>, <profile> and <machine>.\r\n"
    "Attach the file to a new issue as it is.\r\n";

static void beat_line(CrBuf *b, const CrBeat *beat, uint64_t now_ms) {
    cr_key(b, beat->name);
    if (!beat->observed) {
        cr_str(b, "not observed");
    } else if (!beat->last_ms) {
        cr_str(b, "never");
    } else {
        seconds_put(b, now_ms > beat->last_ms ? now_ms - beat->last_ms : 0);
        cr_str(b, " ago, thread ");
        cr_dec(b, beat->thread);
    }
    cr_end_line(b);
}

void cr_hang_head(CrBuf *b, const CrHangFacts *f) {
    cr_str(b, "Anno 117 helper library hang report, version ");
    cr_dec(b, CR_REPORT_VERSION);
    cr_end_line(b);
    cr_str(b, k_hang_holds);
    cr_str(b, "\r\n[hang]\r\n");
    cr_key(b, "time"), cr_str(b, f->time), cr_end_line(b);
    cr_key(b, "report"), cr_dec(b, f->number), cr_str(b, " of at most "), cr_dec(b, CR_HANG_REPORTS);
    cr_str(b, " (the next one only after the UI frame came again)"), cr_end_line(b);
    cr_key(b, "limit"), seconds_put(b, f->limit_ms), cr_end_line(b);
    for (int i = 0; i < f->beat_count; i++) beat_line(b, &f->beats[i], f->now_ms);
    cr_key(b, "ui frames"), cr_dec(b, f->frames), cr_end_line(b);
    cr_key(b, "last state");
    if (f->last_state && f->last_state[0]) {
        cr_str(b, f->last_state), cr_str(b, " (id "), cr_dec(b, f->last_state_id), cr_str(b, "), entered ");
        seconds_put(b, f->now_ms > f->last_state_ms ? f->now_ms - f->last_state_ms : 0);
        cr_str(b, " ago");
    } else {
        cr_str(b, "-");
    }
    cr_end_line(b);
    cr_key(b, "title reached"), cr_str(b, f->title_reached ? "yes" : "no"), cr_end_line(b);
    cr_key(b, "active states"), cr_str(b, f->active && f->active[0] ? f->active : "-"), cr_end_line(b);
}

static const char *const k_thread_states[] = {"walked", "exited", "not readable", "this report's writer, not walked"};

void cr_thread_put(CrBuf *b, const CrThreadFacts *t) {
    int state = t->state >= 0 && t->state <= CR_THREAD_WRITER ? t->state : CR_THREAD_UNREAD;
    cr_str(b, "\r\n[thread]\r\n");
    cr_key(b, "id"), cr_dec(b, t->id), cr_end_line(b);
    if (t->role && t->role[0]) cr_key(b, "role"), cr_str(b, t->role), cr_end_line(b);
    if (t->name && t->name[0]) cr_key(b, "name"), cr_str(b, t->name), cr_end_line(b);
    cr_key(b, "state"), cr_str(b, k_thread_states[state]), cr_end_line(b);
    if (state != CR_THREAD_WALKED) return;
    frames_put(b, t->modules, t->module_count, t->frames, t->frame_count, t->walk_end);
    scan_put(b, t->modules, t->module_count, t->scan, t->scan_at, t->scan_count, "scan ");
}
