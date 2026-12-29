/* The helper library's script surface, declared once: the global table of each module and every function in it, with
   its kind, arguments, results and meaning. The core declares its own tables (script_api.c); everything else
   declares a set in a file of its own, `<folder>_decls_<game>.c`, which registers by being linked (HLIB_SCRIPT_SET).
   The binding layer exposes only what is declared and the host test writes the manifest from the same declarations,
   so panels and the library cannot drift apart. No game dependency. */
#ifndef HLIB_SCRIPT_API_H
#define HLIB_SCRIPT_API_H

#define HLIB_SCRIPT_VERSION 2 /* what HelperLibrary.Version() answers; bump when a declaration changes */

enum { HLIB_SCRIPT_READOUT = 0, HLIB_SCRIPT_ACTION = 1 };

typedef struct {
    const char *table;  /* the global table: its set's prefix, then the module's name */
    const char *module; /* feature key whose module must be running, 0 = always there (the core's own); the default
                           of the table's functions: a merged table's other functions name their own (below) */
    const char *doc;
} HlibScriptTableDecl;

typedef struct {
    const char *table;
    const char *name;
    int kind;
    const char *args;    /* comma-separated names, "" for none; engine ids and GUIDs as numbers */
    const char *returns; /* comma-separated types: number or boolean */
    const char *doc;
    const char *module; /* the function's own module gate; 0 (left out) = its table's. A table that several modules
                           share (one table per 117 system) is present while any of them runs, and a function answers
                           only while its own module runs */
} HlibScriptFnDecl;

/* the declarations of one file: its tables (none for a file that only adds functions to another's) and functions */
typedef struct {
    const char *prefix; /* every table of the set starts with it */
    const HlibScriptTableDecl *tables;
    int ntables;
    const HlibScriptFnDecl *fns;
    int nfns;
} HlibScriptSet;

/* The linker gathers one pointer per linked set between the core's two end marks ($a and $z, script_api.c); no list
   anywhere names the sets, so adding one edits no other file but its folder's sources.lst. */
#pragma section(".hlsd$a", read)
#pragma section(".hlsd$m", read)
#pragma section(".hlsd$z", read)
#define HLIB_SCRIPT_COUNT(a) ((int)(sizeof(a) / sizeof((a)[0])))
#define HLIB_SCRIPT_REGISTER(id) __declspec(allocate(".hlsd$m")) const HlibScriptSet *const id##_scripts = &id##_set;
/* registers the arrays <id>_tables and <id>_fns */
#define HLIB_SCRIPT_SET(id, prefix)                                                                       \
    static const HlibScriptSet id##_set = {prefix, id##_tables, HLIB_SCRIPT_COUNT(id##_tables), id##_fns, \
                                           HLIB_SCRIPT_COUNT(id##_fns)};                                  \
    HLIB_SCRIPT_REGISTER(id)
/* registers <id>_fns alone: further functions of tables another set declares */
#define HLIB_SCRIPT_MORE(id, prefix)                                                              \
    static const HlibScriptSet id##_set = {prefix, 0, 0, id##_fns, HLIB_SCRIPT_COUNT(id##_fns)}; \
    HLIB_SCRIPT_REGISTER(id)

/* the tables the binding layer keeps a revision for and registers (luaapi.c); hlib_script_check fails above it. A capacity
   (every array in script_api.c and luaapi.c is sized by it and bounds-checked), not a quality ceiling: raise it when the
   declarations grow (64 to 80 on 2026-12-18) */
#define HLIB_SCRIPT_TABLES_MAX 80
#define HLIB_SCRIPT_FNS_MAX 1152

/* everything declared: the core's own first, then the sets in link order */
int hlib_script_table_count(void);
const HlibScriptTableDecl *hlib_script_table(int t); /* 0 outside the count */
int hlib_script_fn_count(void);
const HlibScriptFnDecl *hlib_script_fn(int i); /* 0 outside the count */

/* Every table gets this readout from the binding layer itself, so no module declares it. */
#define HLIB_SCRIPT_REVISION "Revision"

/* The branch's table prefix: the tables of the sets declared under `declared` are published to the script state
   under `branch` instead (0 or the same: as declared). Inside the library a table is found by either name. Both
   strings are copied. */
#define HLIB_SCRIPT_NAME_CAP 64
void hlib_script_prefix(const char *declared, const char *branch);
/* the global name table t gets in the script state: out, or the declared name itself */
const char *hlib_script_global(int t, char *out, int cap);

/* The module gates, as pure rules over a predicate "does the module of that feature key run" (the binding passes
   hlib_module_active, a host test its own). */
typedef int (*HlibModuleIs)(const char *module);
#define HLIB_SCRIPT_GATES_MAX 16 /* the most modules one table may gate its functions by (the check refuses more) */
const char *hlib_script_fn_module(int i);                     /* the function's gate: its own module, else its table's; 0 none */
int hlib_script_fn_exposed(int i, HlibModuleIs is_active);    /* 1 when the function's gate is open */
/* the distinct modules that gate table t's functions (the table's own when it has none): how many, the first cap in
   out; *has_core is 1 when a function has no gate at all, which makes the table always present */
int hlib_script_table_modules(int t, const char **out, int cap, int *has_core);
int hlib_script_table_exposed(int t, HlibModuleIs is_active); /* 1 when the table is present: no gate, or any of its modules runs */

int hlib_script_table_index(const char *table);                 /* -1 if not declared */
int hlib_script_fn_index(const char *table, const char *name); /* -1 if not declared */
/* 1 when the declarations are well formed; otherwise 0 and the reason in why. */
int hlib_script_check(char *why, int cap);
/* The manifest as JSON; its length, or -1 when cap is too small. */
int hlib_script_manifest(char *out, int cap);

#endif
