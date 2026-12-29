/* Host test of the declarations' registration (script_api.h): sets that are linked in are collected after the core's
   own, a set may add functions to another's table, and a malformed set is refused. build.cmd test. */
#include "script_api.h"
#include <stdio.h>
#include <string.h>
#include "hosttest.h"

static const HlibScriptTableDecl one_tables[] = {{"TestOne", "one", "the first test table"}};
static const HlibScriptFnDecl one_fns[] = {{"TestOne", "First", HLIB_SCRIPT_READOUT, "", "number", "a number"}};
HLIB_SCRIPT_SET(one, "Test")

static const HlibScriptFnDecl more_fns[] = {{"TestOne", "Second", HLIB_SCRIPT_ACTION, "", "boolean", "an action"}};
HLIB_SCRIPT_MORE(more, "Test")

/* a table without the prefix its set names: the check refuses it */
static const HlibScriptTableDecl bad_tables[] = {{"OtherName", "bad", "a table of another prefix"}};
static const HlibScriptFnDecl bad_fns[] = {{"OtherName", "First", HLIB_SCRIPT_READOUT, "", "number", "a number"}};
HLIB_SCRIPT_SET(bad, "Test")

/* one table that two modules fill: the table's module is the default, a function may name its own */
static const HlibScriptTableDecl merged_tables[] = {{"TestMerged", "mergea", "a table of two modules"}};
static const HlibScriptFnDecl merged_fns[] = {
    {"TestMerged", "FromA", HLIB_SCRIPT_READOUT, "", "number", "of the table's own module"},
    {"TestMerged", "FromB", HLIB_SCRIPT_READOUT, "", "number", "of the second module", "mergeb"},
};
HLIB_SCRIPT_SET(merged, "Test")

static const char *s_running; /* the one module that runs in these checks, 0 none */
static int module_runs(const char *module) { return s_running && !strcmp(module, s_running); }

static void test_gates(void) {
    const char *mods[HLIB_SCRIPT_GATES_MAX + 1];
    int core = -1, merged = hlib_script_table_index("TestMerged");
    int a = hlib_script_fn_index("TestMerged", "FromA"), b = hlib_script_fn_index("TestMerged", "FromB");
    CHECK(merged > 0 && a >= 0 && b >= 0);
    CHECK(!strcmp(hlib_script_fn_module(a), "mergea") && !strcmp(hlib_script_fn_module(b), "mergeb"));
    CHECK(hlib_script_table_modules(merged, mods, HLIB_SCRIPT_GATES_MAX + 1, &core) == 2 && core == 0);
    CHECK(!strcmp(mods[0], "mergea") && !strcmp(mods[1], "mergeb"));
    s_running = "mergea"; /* the second module is switched off: only the first one's function is there */
    CHECK(hlib_script_fn_exposed(a, module_runs) && !hlib_script_fn_exposed(b, module_runs));
    CHECK(hlib_script_table_exposed(merged, module_runs));
    s_running = "mergeb";
    CHECK(!hlib_script_fn_exposed(a, module_runs) && hlib_script_fn_exposed(b, module_runs));
    CHECK(hlib_script_table_exposed(merged, module_runs));
    s_running = 0; /* none runs: the table is not there at all */
    CHECK(!hlib_script_fn_exposed(a, module_runs) && !hlib_script_fn_exposed(b, module_runs));
    CHECK(!hlib_script_table_exposed(merged, module_runs));
    CHECK(!hlib_script_fn_exposed(a, 0)); /* no predicate: nothing runs */
    /* a table of one module is unchanged by the per-function gate: its functions follow the table's */
    int one = hlib_script_table_index("TestOne"), first = hlib_script_fn_index("TestOne", "First");
    CHECK(!strcmp(hlib_script_fn_module(first), "one") && hlib_script_table_modules(one, mods, 2, &core) == 1);
    /* the core's own tables have no gate at all */
    int version = hlib_script_fn_index("HelperLibrary", "Version");
    CHECK(!hlib_script_fn_module(version) && hlib_script_fn_exposed(version, module_runs));
    CHECK(hlib_script_table_exposed(0, module_runs) && hlib_script_table_modules(0, mods, 2, &core) == 0 && core == 1);
    CHECK(hlib_script_fn_module(-1) == 0 && hlib_script_table_modules(-1, mods, 2, &core) == 0);
}

static char s_manifest[65536];

int main(void) {
    char why[200];
    int one = hlib_script_table_index("TestOne");
    CHECK(hlib_script_table_index("HelperLibrary") == 0);
    CHECK(one > 0 && hlib_script_table_index("OtherName") > 0);
    CHECK(hlib_script_fn_index("TestOne", "First") >= 0);
    CHECK(hlib_script_fn_index("TestOne", "Second") >= 0);
    CHECK(!hlib_script_check(why, sizeof(why)) && strstr(why, "OtherName"));
    CHECK(hlib_script_manifest(s_manifest, sizeof(s_manifest)) > 0);
    CHECK(strstr(s_manifest, "\"table\": \"TestOne\"") && strstr(s_manifest, "\"name\": \"Second\""));
    /* only a function that names its own module carries it in the manifest */
    CHECK(strstr(s_manifest, "\"doc\": \"of the second module\", \"module\": \"mergeb\"}"));
    CHECK(!strstr(s_manifest, "\"doc\": \"of the table's own module\", \"module\""));
    test_gates();
    puts(fails ? "scriptsets checks FAILED" : "scriptsets_test: all passed");
    HOSTTEST_END("scriptsets_test");
}
