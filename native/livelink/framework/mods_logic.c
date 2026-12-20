/* The mods index's pure parts: the walk's rules, the index table and the branch's data place (mods_logic.h). */
#include "mods_logic.h"
#include "util.h"
#include <stdlib.h>
#include <string.h>

int mds_name_matches(const char *file, const char *pattern) {
    if (pattern[0] != '*') return hlib_same_word(file, pattern);
    size_t a = strlen(file), b = strlen(pattern + 1);
    return a >= b && hlib_same_word(file + a - b, pattern + 1);
}

int mds_walk_enters(const char *name, int depth, int is_dir) {
    /* a mod folder whose name starts with "-" is skipped by the game's loader, so it is not ours to read either */
    if (name[0] == '.' || (depth == 0 && name[0] == '-')) return 0;
    return !is_dir || depth < MDS_MAX_DEPTH;
}

int mds_is_indexed(const char *name) { return mds_name_matches(name, "assets.xml") || mds_name_matches(name, "*.json"); }

MdsFile *mds_index_add(MdsIndex *x, const char *path, int name_at) {
    size_t n = strlen(path);
    if (name_at < 0 || (size_t)name_at > n || !hlib_grow((void **)&x->f, &x->cap, x->n + 1, sizeof(MdsFile))) return NULL;
    char *copy = (char *)malloc(n + 1);
    if (!copy) return NULL;
    memcpy(copy, path, n + 1);
    MdsFile *f = &x->f[x->n++];
    f->path = copy;
    f->name = copy + name_at;
    f->text = NULL;
    f->len = 0;
    f->game = NULL;
    return f;
}

MdsFile *mds_index_add_game(MdsIndex *x, const char *label, const char *root, const char *game) {
    size_t a = strlen(label), r = strlen(root), g = strlen(game), n = a + 1 + (g - r);
    if (g <= r || strncmp(game, root, r) || !hlib_grow((void **)&x->f, &x->cap, x->n + 1, sizeof(MdsFile))) return NULL;
    char *copy = (char *)malloc(n + 1 + g + 1);
    if (!copy) return NULL;
    memcpy(copy, label, a);
    copy[a] = '\\';
    for (size_t i = r; i < g; i++) copy[a + 1 + i - r] = game[i] == '/' ? '\\' : game[i];
    copy[n] = 0;
    memcpy(copy + n + 1, game, g + 1);
    char *name = strrchr(copy, '\\');
    MdsFile *f = &x->f[x->n++];
    f->path = copy;
    f->name = name + 1;
    f->text = NULL;
    f->len = 0;
    f->game = copy + n + 1;
    return f;
}

int mds_index_find(const MdsIndex *x, const char *path) {
    for (int i = 0; i < x->n; i++)
        if (!strcmp(x->f[i].path, path)) return i;
    return -1;
}

int mds_index_next(const MdsIndex *x, const char *pattern, int from) {
    for (int i = from < 0 ? 0 : from; i < x->n; i++)
        if (mds_name_matches(x->f[i].name, pattern)) return i;
    return -1;
}

void mds_index_free(MdsIndex *x, void (*free_text)(char *)) {
    for (int i = 0; i < x->n; i++) {
        if (x->f[i].text && free_text) free_text(x->f[i].text);
        free(x->f[i].path);
    }
    free(x->f);
    x->f = NULL;
    x->n = x->cap = 0;
}

void mds_place_default(MdsPlace *p, const char *document) {
    memset(p, 0, sizeof(*p));
    memcpy(p->folders[0], MDS_DEFAULT_FOLDER, sizeof(MDS_DEFAULT_FOLDER));
    p->folder_count = 1;
    if (document) hlib_format(p->main_document, MDS_NAME_CAP, "%s", document);
}

int mds_folder_ok(const char *rel) {
    size_t n = strlen(rel);
    if (!n || n >= MDS_FOLDER_CAP || rel[0] == '/' || rel[0] == '\\') return 0;
    for (size_t i = 0; i < n; i++) {
        unsigned char c = (unsigned char)rel[i];
        if (c < 0x20 || c > 0x7e || c == ':' || c == '*' || c == '?' || c == '"' || c == '<' || c == '>' || c == '|') return 0;
    }
    /* ".." as a whole path part: a place outside the game's Documents folder */
    for (const char *p = rel; *p;) {
        const char *e = p;
        while (*e && *e != '/' && *e != '\\') e++;
        if (e - p == 2 && p[0] == '.' && p[1] == '.') return 0;
        p = *e ? e + 1 : e;
    }
    return 1;
}

int mds_document_name_ok(const char *name) {
    size_t n = strlen(name);
    if (n < 6 || n >= MDS_NAME_CAP || strchr(name, '/') || strchr(name, '\\') || strstr(name, "..")) return 0;
    return mds_folder_ok(name) && mds_name_matches(name, "*.json");
}

/* the value of a top-level member of the object at p, 0 none */
static const char *member(const char *p, const char *e, const char *key, const char **end) {
    char k[48];
    const char *v;
    p = hlib_json_ws(p, e);
    if (p >= e || *p != '{') return NULL;
    while ((p = hlib_json_next(p, e, k, sizeof(k), &v)) != NULL)
        if (0 == strcmp(k, key)) {
            *end = p;
            return v;
        }
    return NULL;
}

const char *mds_library_member(const char *text, size_t len, const char *key, const char **end) {
    const char *le, *lib = member(text, text + len, "library", &le);
    return lib ? member(lib, le, key, end) : NULL;
}

/* a JSON string at v copied whole; 0 when v is no string or it does not fit */
static int string_at(const char *v, const char *e, char *out, int cap) {
    int n = 0;
    if (!v || v >= e || *v != '"') return 0;
    for (v++; v < e && *v != '"'; v++) {
        if (*v == '\\' || n >= cap - 1) return 0;
        out[n++] = *v;
    }
    out[n] = 0;
    return v < e;
}

static int place_folders(const char *v, const char *e, MdsPlace *p, const char **why) {
    const char *x, *q = v;
    int n = 0;
    if (*v != '[') return *why = "documents.folders is not a list", -1;
    while ((q = hlib_json_elem(q, e, &x)) != NULL) {
        if (n >= MDS_FOLDERS) return *why = "documents.folders names more folders than the library reads", -1;
        if (!string_at(x, e, p->folders[n], MDS_FOLDER_CAP) || !mds_folder_ok(p->folders[n]))
            return *why = "documents.folders names a folder outside the game's Documents folder or not as text", -1;
        n++;
    }
    if (!n) return *why = "documents.folders is empty", -1;
    p->folder_count = n;
    return 1;
}

int mds_place_from_record(const char *text, size_t len, const char *document, MdsPlace *out, const char **why) {
    MdsPlace p;
    const char *de, *v, *ve, *docs;
    char k[48];
    mds_place_default(out, document);
    *why = "";
    docs = text ? mds_library_member(text, len, "documents", &de) : NULL;
    if (!docs) return 0;
    if (*docs != '{') return *why = "library.documents is not an object", -1;
    mds_place_default(&p, document);
    for (const char *q = docs; (q = hlib_json_next(q, de, k, sizeof(k), &v)) != NULL;) {
        ve = q;
        if (0 == strcmp(k, "folders")) {
            if (place_folders(v, ve, &p, why) < 0) return -1;
        } else if (0 == strcmp(k, "main_document")) {
            if (!string_at(v, ve, p.main_document, MDS_NAME_CAP) || !mds_document_name_ok(p.main_document))
                return *why = "documents.main_document is not a plain .json file name", -1;
        } else if (0 == strcmp(k, "addon_document")) {
            if (!string_at(v, ve, p.addon_document, MDS_NAME_CAP) || !mds_document_name_ok(p.addon_document))
                return *why = "documents.addon_document is not a plain .json file name", -1;
        }
    }
    *out = p;
    return 1;
}

/* letters, digits and `_` (a save prefix: `.` too), the first a letter: a script global and a field name of a save */
static int prefix_ok(const char *s, int dot) {
    if (!((*s >= 'A' && *s <= 'Z') || (*s >= 'a' && *s <= 'z'))) return 0;
    for (; *s; s++)
        if (!((*s >= 'A' && *s <= 'Z') || (*s >= 'a' && *s <= 'z') || (*s >= '0' && *s <= '9') || *s == '_' || (dot && *s == '.')))
            return 0;
    return 1;
}

/* one prefix of the record into out: 1 read, 0 not named, -1 refused */
static int prefix_from(const char *text, size_t len, const char *key, int dot, char *out, int cap) {
    char got[MDS_TABLE_PREFIX_CAP];
    const char *e, *v = text ? mds_library_member(text, len, key, &e) : NULL;
    if (!v) return 0;
    if (!string_at(v, e, got, cap) || !prefix_ok(got, dot)) return -1;
    memcpy(out, got, strlen(got) + 1);
    return 1;
}

int mds_names_from_record(const char *text, size_t len, const char *table_prefix, const char *save_prefix, MdsNames *out,
                          const char **why) {
    MdsNames n, dflt;
    memset(&dflt, 0, sizeof(dflt));
    hlib_format(dflt.table_prefix, MDS_TABLE_PREFIX_CAP, "%s", table_prefix ? table_prefix : "");
    hlib_format(dflt.save_prefix, MDS_SAVE_PREFIX_CAP, "%s", save_prefix ? save_prefix : "");
    n = *out = dflt;
    *why = "";
    int t = prefix_from(text, len, "table_prefix", 0, n.table_prefix, MDS_TABLE_PREFIX_CAP);
    int s = prefix_from(text, len, "save_prefix", 1, n.save_prefix, MDS_SAVE_PREFIX_CAP);
    if (t < 0) return *why = "library.table_prefix is not a short name of letters and digits", -1;
    if (s < 0) return *why = "library.save_prefix is not a short name of letters, digits and dots", -1;
    *out = n;
    return t | s;
}

int mds_place_text(const MdsPlace *p, char *out, int cap) {
    int n = 0;
    for (int i = 0; i < p->folder_count; i++) n += hlib_format(out + n, cap - n, i ? ", %s" : "%s", p->folders[i]);
    n += hlib_format(out + n, cap - n, "; main document %s", p->main_document);
    return n + (p->addon_document[0] ? hlib_format(out + n, cap - n, ", add-on document %s", p->addon_document) : 0);
}

int mds_place_equal(const MdsPlace *a, const MdsPlace *b) {
    if (a->folder_count != b->folder_count || !hlib_same_word(a->main_document, b->main_document)) return 0;
    if (!hlib_same_word(a->addon_document, b->addon_document)) return 0;
    for (int i = 0; i < a->folder_count; i++)
        if (!hlib_same_word(a->folders[i], b->folders[i])) return 0;
    return 1;
}
