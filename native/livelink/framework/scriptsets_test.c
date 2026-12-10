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
    puts(fails ? "scriptsets checks FAILED" : "scriptsets_test: all passed");
    HOSTTEST_END("scriptsets_test");
}
