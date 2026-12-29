/* The live link, pure (livelink_logic.h): what it reads of the mod loader's log (a pass's end and its problems, the
   new lines for a client that follows them) and the limits on what it keeps and logs. livelink_test.c covers it.
   Start at ll_pass_scan. */
#include "livelink_logic.h"
#include "utf8.h"
#include "util.h"
#include <stdio.h>
#include <string.h>

#define STALL_MAX_S 86400
#define EVENTS_MAX 256
#define EVENT_BYTES_MAX (4u << 20)

int ll_log_take(LLLogBudget *b, uint64_t now_ms, int per_minute, int *held) {
    *held = 0;
    if (!b->since || now_ms - b->since >= 60000) *held = b->held, b->since = now_ms ? now_ms : 1, b->used = b->held = 0;
    if (b->used >= per_minute) {
        b->held++;
        return 0;
    }
    b->used++;
    return 1;
}

int ll_stall_ms(int seconds, int min_ms) {
    int ms = (seconds > STALL_MAX_S ? STALL_MAX_S : seconds < 0 ? 0 : seconds) * 1000; /* clamped first: no overflow */
    return ms < min_ms ? min_ms : ms;
}

int ll_event_fits(int count, size_t bytes, size_t add) {
    return count < EVENTS_MAX && add <= EVENT_BYTES_MAX && bytes <= EVENT_BYTES_MAX - add;
}

/* the loader's log */

void ll_pass_scan(const char *text, size_t len, LLPass *p) {
    size_t i = 0;
    memset(p, 0, sizeof *p);
    while (i < len) {
        size_t j = i;
        char line[512];
        size_t k;
        const char *at;
        while (j < len && text[j] != '\n') j++;
        k = j - i < sizeof line - 1 ? j - i : hlib_utf8_cut(text + i, sizeof line - 1);
        memcpy(line, text + i, k), line[k] = 0;
        if (k && line[k - 1] == '\r') line[k - 1] = 0;
        if ((at = strstr(line, "Patching completed in "))) p->completed = 1, p->seconds = hlib_atof(at + 22);
        else {
            int problem = 0;
            if (strstr(line, "[warning]")) p->warnings++, problem = 1;
            if (strstr(line, "[error]") || strstr(line, "[critical]")) p->errors++, problem = 1; /* spdlog's two failing levels */
            if (strstr(line, "No matching node")) p->no_matching_node++, problem = 1;
            if (strstr(line, "Can't find file to patch")) p->missing_file++, problem = 1;
            if (problem && !p->first_problem[0]) {
                const char *first = strchr(line, ']'), *second = first ? strchr(first + 1, ']') : NULL;
                at = second ? second + 1 : line; /* the text after the second bracket pair, a space and all */
                if (second && *at == ' ') at++;
                snprintf(p->first_problem, sizeof p->first_problem, "%s", at);
                p->first_problem[hlib_utf8_cut(p->first_problem, strlen(p->first_problem))] = 0;
            }
        }
        i = j + 1;
    }
}

void ll_pass_add(LLPass *sum, const LLPass *part) {
    sum->warnings += part->warnings, sum->errors += part->errors;
    sum->no_matching_node += part->no_matching_node, sum->missing_file += part->missing_file;
    if (part->completed) sum->completed = 1, sum->seconds = part->seconds;
    if (!sum->first_problem[0]) memcpy(sum->first_problem, part->first_problem, sizeof sum->first_problem);
}

size_t ll_log_complete(const char *text, size_t len) {
    while (len && text[len - 1] != '\n') len--;
    return len;
}

int ll_log_json(char *out, size_t cap, const char *text, size_t len, int max_lines) {
    size_t used = (size_t)snprintf(out, cap, "{\"lines\":["), at = 0;
    int lines = 0, skipped = 0;
    while (at < len) {
        char line[512], esc[3100];
        size_t k = 0;
        while (at + k < len && text[at + k] != '\n' && k < sizeof line - 1) k++;
        if (k == sizeof line - 1) k = hlib_utf8_cut(text + at, k); /* a longer line goes on as the next one */
        memcpy(line, text + at, k), line[k] = 0;
        at += k + (at + k < len && text[at + k] == '\n');
        if (k && line[k - 1] == '\r') line[k - 1] = 0;
        if (lines >= max_lines || ll_json_escape(line, esc, sizeof esc) < 0 || used + strlen(esc) + 80 >= cap) {
            skipped++;
            continue;
        }
        used += (size_t)snprintf(out + used, cap - used, "%s\"%s\"", lines ? "," : "", esc);
        lines++;
    }
    if (skipped) {
        used += (size_t)snprintf(out + used, cap - used, "%s\"%d lines skipped\"", lines ? "," : "", skipped);
        lines++;
    }
    snprintf(out + used, cap - used, "]}");
    return lines;
}
