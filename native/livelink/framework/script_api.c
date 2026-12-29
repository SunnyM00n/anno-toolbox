/* The script surface (script_api.h): the core's own tables, the collection of every linked set and the manifest
   writer. A module's table does not go here: it goes into its folder's <folder>_decls_<game>.c (recipe). */
#include "script_api.h"
#include <windows.h>

static const HlibScriptTableDecl core_tables[] = {
    {"HelperLibrary", 0, "the library itself: present whenever it runs, whatever is turned on"},
    {"HelperLink", 0, "the live link to the Toolbox (the companion mod's key binding and label): whether it is connected, and sending the selected object to it"},
};

static const HlibScriptFnDecl core_fns[] = {
    {"HelperLink", "Connected", HLIB_SCRIPT_READOUT, "", "boolean", "true: the Toolbox is connected to the live link"},
    {"HelperLink", "EditSelected", HLIB_SCRIPT_ACTION, "", "boolean",
     "Sends the selected object to the Toolbox as an edit request, as Ctrl+Shift+E does. True when it was queued."},
    {"HelperLibrary", "Version", HLIB_SCRIPT_READOUT, "", "number", "the version of this script surface"},
    {"HelperLibrary", "Available", HLIB_SCRIPT_READOUT, "", "boolean", "true: the library runs"},
    {"HelperLibrary", "Enabled", HLIB_SCRIPT_READOUT, "module", "boolean",
     "whether the feature module of that setting is on. A panel's root visibility binds to it."},
    {"HelperLibrary", "LocalOwner", HLIB_SCRIPT_READOUT, "", "number",
     "GUID of the participant this client plays, 0 outside a game"},
    {"HelperLibrary", "ParticipantCount", HLIB_SCRIPT_READOUT, "", "number", "how many participants the game has"},
    {"HelperLibrary", "ParticipantAt", HLIB_SCRIPT_READOUT, "index", "number, number, boolean, number",
     "participant 1..count: GUID, kind (0 human, 1 rival, 2 third party, 3 virtual), AI, difficulty "
     "(0 easy, 1 medium, 2 hard, -1 none)"},
};

static const HlibScriptSet core_set = {"Helper", core_tables, HLIB_SCRIPT_COUNT(core_tables), core_fns,
                                       HLIB_SCRIPT_COUNT(core_fns)};

/* the marks around the linked sets' pointers; the linker may pad between them with zeros */
__declspec(allocate(".hlsd$a")) static const HlibScriptSet *const s_first = 0;
__declspec(allocate(".hlsd$z")) static const HlibScriptSet *const s_last = 0;

static const HlibScriptTableDecl *s_tables[HLIB_SCRIPT_TABLES_MAX];
static const char *s_prefix[HLIB_SCRIPT_TABLES_MAX]; /* the prefix of each table's set */
static const HlibScriptFnDecl *s_fns[HLIB_SCRIPT_FNS_MAX];
static int s_ntables, s_nfns, s_over;
static INIT_ONCE s_once = INIT_ONCE_STATIC_INIT;

static void take(const HlibScriptSet *set) {
    for (int i = 0; i < set->ntables; i++) {
        if (s_ntables >= HLIB_SCRIPT_TABLES_MAX) {
            s_over = 1;
            break;
        }
        s_prefix[s_ntables] = set->prefix;
        s_tables[s_ntables++] = &set->tables[i];
    }
    for (int i = 0; i < set->nfns; i++) {
        if (s_nfns >= HLIB_SCRIPT_FNS_MAX) {
            s_over = 1;
            break;
        }
        s_fns[s_nfns++] = &set->fns[i];
    }
}

static BOOL CALLBACK collect_once(PINIT_ONCE once, PVOID arg, PVOID *ctx) {
    (void)once, (void)arg, (void)ctx;
    take(&core_set);
    for (const HlibScriptSet *const volatile *p = &s_first + 1; p < &s_last; p++)
        if (*p) take(*p);
    return TRUE;
}

static void collect(void) { InitOnceExecuteOnce(&s_once, collect_once, NULL, NULL); }

int hlib_script_table_count(void) {
    collect();
    return s_ntables;
}

const HlibScriptTableDecl *hlib_script_table(int t) { return t >= 0 && t < hlib_script_table_count() ? s_tables[t] : 0; }

int hlib_script_fn_count(void) {
    collect();
    return s_nfns;
}

const HlibScriptFnDecl *hlib_script_fn(int i) { return i >= 0 && i < hlib_script_fn_count() ? s_fns[i] : 0; }

static int str_eq(const char *a, const char *b) {
    for (; *a && *a == *b; a++, b++) {
    }
    return *a == *b;
}

/* the branch's table prefix: s_branch "" while the declared names are published */
static char s_declared[HLIB_SCRIPT_NAME_CAP / 2], s_branch[HLIB_SCRIPT_NAME_CAP / 2];

static void copy_prefix(char *out, const char *s) {
    int n = 0;
    for (; s && s[n] && n < HLIB_SCRIPT_NAME_CAP / 2 - 1; n++) out[n] = s[n];
    out[n] = 0;
}

void hlib_script_prefix(const char *declared, const char *branch) {
    int same = !declared || !branch || str_eq(declared, branch);
    copy_prefix(s_declared, same ? "" : declared);
    copy_prefix(s_branch, same ? "" : branch);
}

const char *hlib_script_global(int t, char *out, int cap) {
    const HlibScriptTableDecl *d = hlib_script_table(t);
    if (!d || !s_branch[0] || !str_eq(s_prefix[t], s_declared)) return d ? d->table : "";
    const char *rest = d->table;
    for (const char *p = s_declared; *p; p++) rest++; /* every table of a set starts with its prefix */
    int n = 0;
    for (const char *p = s_branch; *p && n < cap - 1; p++) out[n++] = *p;
    for (; *rest && n < cap - 1; rest++) out[n++] = *rest;
    out[n] = 0;
    return *rest ? d->table : out;
}

int hlib_script_table_index(const char *table) {
    char published[HLIB_SCRIPT_NAME_CAP];
    for (int i = 0; i < hlib_script_table_count(); i++)
        if (str_eq(s_tables[i]->table, table)) return i;
    for (int i = 0; s_branch[0] && i < s_ntables; i++)
        if (str_eq(hlib_script_global(i, published, sizeof(published)), table)) return i;
    return -1;
}

int hlib_script_fn_index(const char *table, const char *name) {
    int t = hlib_script_table_index(table);
    const char *declared = t >= 0 ? s_tables[t]->table : table; /* a set may add functions to a table it declares */
    for (int i = 0; i < hlib_script_fn_count(); i++)
        if (str_eq(s_fns[i]->table, declared) && str_eq(s_fns[i]->name, name)) return i;
    return -1;
}

const char *hlib_script_fn_module(int i) {
    const HlibScriptFnDecl *f = hlib_script_fn(i);
    int t = f ? hlib_script_table_index(f->table) : -1;
    return !f ? 0 : f->module ? f->module : t >= 0 ? s_tables[t]->module : 0;
}

int hlib_script_fn_exposed(int i, HlibModuleIs is_active) {
    const char *m = hlib_script_fn_module(i);
    return !m || (is_active && is_active(m));
}

/* adds m to the n modules kept in out (room for cap); the new count */
static int add_module(const char **out, int n, int cap, const char *m) {
    for (int k = 0; k < n && k < cap; k++)
        if (str_eq(out[k], m)) return n;
    if (n < cap) out[n] = m;
    return n + 1; /* past cap it only counts: the check refuses a table with more than the gates allow */
}

int hlib_script_table_modules(int t, const char **out, int cap, int *has_core) {
    const HlibScriptTableDecl *d = hlib_script_table(t);
    int n = 0, nfn = 0;
    *has_core = 0;
    if (!d) return 0;
    for (int i = 0; i < hlib_script_fn_count(); i++) {
        if (!str_eq(s_fns[i]->table, d->table)) continue;
        const char *m = hlib_script_fn_module(i);
        nfn++;
        if (m)
            n = add_module(out, n, cap, m);
        else
            *has_core = 1;
    }
    if (!nfn) { /* a table with no function of its own: its own gate */
        if (d->module) n = add_module(out, n, cap, d->module);
        *has_core = d->module == 0;
    }
    return n;
}

int hlib_script_table_exposed(int t, HlibModuleIs is_active) {
    const char *mods[HLIB_SCRIPT_GATES_MAX];
    int core = 0, n = hlib_script_table_modules(t, mods, HLIB_SCRIPT_GATES_MAX, &core);
    if (n > HLIB_SCRIPT_GATES_MAX) n = HLIB_SCRIPT_GATES_MAX;
    for (int k = 0; !core && k < n; k++) core = is_active && is_active(mods[k]);
    return core;
}

typedef struct {
    char *p;
    int n, cap, over;
} Out;

static void put(Out *o, const char *s) {
    for (; *s; s++) {
        if (o->n + 1 >= o->cap) {
            o->over = 1;
            return;
        }
        o->p[o->n++] = *s;
    }
    o->p[o->n] = 0;
}

static void put_str(Out *o, const char *s) {
    char c[3] = {0, 0, 0};
    put(o, "\"");
    for (; *s; s++) {
        c[0] = *s == '"' || *s == '\\' ? '\\' : *s;
        c[1] = c[0] == '\\' ? *s : 0;
        put(o, c);
    }
    put(o, "\"");
}

/* a comma-separated list as a JSON array of strings */
static void put_list(Out *o, const char *s) {
    char item[64];
    int k = 0, first = 1;
    put(o, "[");
    for (;; s++) {
        if (*s == ',' || !*s) {
            while (k && item[k - 1] == ' ') k--;
            item[k] = 0;
            if (k) {
                put(o, first ? "" : ", ");
                put_str(o, item);
                first = 0;
            }
            k = 0;
            if (!*s) break;
        } else if (k < (int)sizeof(item) - 1 && !(k == 0 && *s == ' ')) {
            item[k++] = *s;
        }
    }
    put(o, "]");
}

/* module: the function's own gate when it differs from its table's (a merged table), else 0 */
static void put_fn(Out *o, const HlibScriptFnDecl *f, int last) {
    put(o, "        {\"name\": ");
    put_str(o, f->name);
    put(o, f->kind == HLIB_SCRIPT_ACTION ? ", \"kind\": \"action\", \"args\": " : ", \"kind\": \"readout\", \"args\": ");
    put_list(o, f->args);
    put(o, ", \"returns\": ");
    put_list(o, f->returns);
    put(o, ", \"doc\": ");
    put_str(o, f->doc);
    if (f->module) {
        put(o, ", \"module\": ");
        put_str(o, f->module);
    }
    put(o, last ? "}\n" : "},\n");
}

int hlib_script_manifest(char *out, int cap) {
    Out o = {out, 0, cap, 0};
    if (cap < 1) return -1;
    out[0] = 0;
    put(&o, "{\n  \"about\": \"The helper library's script functions: one global table per module, called with a colon "
            "(the table as self) or a dot. Written by the library's host test from its declarations; do not edit.\",\n");
    put(&o, "  \"version\": ");
    char v[12];
    int n = 0, x = HLIB_SCRIPT_VERSION;
    do v[n++] = (char)('0' + x % 10); while ((x /= 10) && n < 11);
    for (int i = 0; i < n / 2; i++) {
        char t = v[i];
        v[i] = v[n - 1 - i];
        v[n - 1 - i] = t;
    }
    v[n] = 0;
    put(&o, v);
    put(&o, ",\n  \"tables\": [\n");
    for (int t = 0; t < hlib_script_table_count(); t++) {
        const HlibScriptTableDecl *d = s_tables[t];
        put(&o, "    {\"table\": ");
        put_str(&o, d->table);
        put(&o, ", \"module\": ");
        if (d->module)
            put_str(&o, d->module);
        else
            put(&o, "null");
        put(&o, ", \"doc\": ");
        put_str(&o, d->doc);
        put(&o, ",\n      \"functions\": [\n");
        int last = -1;
        for (int i = 0; i < s_nfns; i++)
            if (str_eq(s_fns[i]->table, d->table)) last = i;
        const HlibScriptFnDecl revision = {d->table, HLIB_SCRIPT_REVISION, HLIB_SCRIPT_READOUT, "", "number",
               "bumped whenever anything this table shows changed; a binding refreshes on a change", 0};
        put_fn(&o, &revision, last < 0);
        for (int i = 0; i < s_nfns; i++)
            if (str_eq(s_fns[i]->table, d->table)) put_fn(&o, s_fns[i], i == last);
        put(&o, t + 1 < s_ntables ? "      ]},\n" : "      ]}\n");
    }
    put(&o, "  ]\n}\n");
    return o.over ? -1 : o.n;
}

static int fail(char *why, int cap, const char *a, const char *b) {
    Out o = {why, 0, cap, 0};
    if (cap > 0) why[0] = 0;
    put(&o, a);
    put(&o, b);
    return 0;
}

/* number, boolean, or string: a text the game itself made (the island's name), never words of the library's own */
static int is_type(const char *s, int n) {
    return (n == 6 && s[0] == 'n' && s[1] == 'u' && s[2] == 'm' && s[3] == 'b' && s[4] == 'e' && s[5] == 'r') ||
           (n == 7 && s[0] == 'b' && s[1] == 'o' && s[2] == 'o' && s[3] == 'l' && s[4] == 'e' && s[5] == 'a' &&
            s[6] == 'n') ||
           (n == 6 && s[0] == 's' && s[1] == 't' && s[2] == 'r' && s[3] == 'i' && s[4] == 'n' && s[5] == 'g');
}

int hlib_script_check(char *why, int cap) {
    collect();
    if (s_over) return fail(why, cap, "more declarations than the binding keeps: ", "raise HLIB_SCRIPT_TABLES_MAX or HLIB_SCRIPT_FNS_MAX");
    if (s_nfns * 100 > HLIB_SCRIPT_FNS_MAX * 95) /* the build stops while there is room left to raise it by hand */
        return fail(why, cap, "the function declarations use over 95 % of HLIB_SCRIPT_FNS_MAX (script_api.h): raise it: ", "HLIB_SCRIPT_FNS_MAX");
    for (int t = 0; t < s_ntables; t++) {
        const char *name = s_tables[t]->table, *pre = s_prefix[t];
        for (int k = 0; pre[k]; k++)
            if (name[k] != pre[k]) return fail(why, cap, "table name without its set's prefix: ", name);
        if (hlib_script_table_index(name) != t) return fail(why, cap, "table declared twice: ", name);
        const char *gates[HLIB_SCRIPT_GATES_MAX + 1];
        int core = 0;
        if (hlib_script_table_modules(t, gates, HLIB_SCRIPT_GATES_MAX + 1, &core) > HLIB_SCRIPT_GATES_MAX)
            return fail(why, cap, "table gated by more modules than HLIB_SCRIPT_GATES_MAX: ", name);
    }
    for (int i = 0; i < s_nfns; i++) {
        const HlibScriptFnDecl *f = s_fns[i];
        if (hlib_script_table_index(f->table) < 0) return fail(why, cap, "function of an undeclared table: ", f->name);
        if (hlib_script_fn_index(f->table, f->name) != i) return fail(why, cap, "function declared twice: ", f->name);
        if (str_eq(f->name, HLIB_SCRIPT_REVISION)) return fail(why, cap, "Revision is added by the binding: ", f->table);
        if (f->name[0] < 'A' || f->name[0] > 'Z') return fail(why, cap, "function names start upper case: ", f->name);
        if (f->kind != HLIB_SCRIPT_READOUT && f->kind != HLIB_SCRIPT_ACTION) return fail(why, cap, "bad kind: ", f->name);
        if (!f->doc[0]) return fail(why, cap, "function without a meaning: ", f->name);
        if (!f->returns[0]) return fail(why, cap, "function without a result: ", f->name);
        const char *s = f->returns;
        while (*s) {
            while (*s == ' ' || *s == ',') s++;
            int n = 0;
            while (s[n] && s[n] != ',' && s[n] != ' ') n++;
            if (n && !is_type(s, n)) return fail(why, cap, "results are numbers, booleans or game texts: ", f->name);
            s += n;
        }
    }
    return 1;
}
