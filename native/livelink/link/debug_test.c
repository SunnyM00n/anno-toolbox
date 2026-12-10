/* Host test of the live link's debug commands (debug_logic.c): the table, the typed values, the Lua of each step, the
   probe's reading and the answers. No game needed. */
#define _CRT_SECURE_NO_WARNINGS
#include "debug_logic.h"
#include "hosttest.h"

#include <stdio.h>
#include <string.h>

static int call_of(const char *id, const char *name, double v, int is_bool, char *call, const char **why) {
    char names[1][DBG_NAME_LEN] = {{0}};
    double num[1] = {v};
    char isbool[1] = {(char)is_bool};
    const DbgCommand *c = dbg_find(id);
    if (!name) return dbg_call(c, (const char(*)[DBG_NAME_LEN])names, num, isbool, 0, call, 200, why);
    snprintf(names[0], DBG_NAME_LEN, "%s", name);
    return dbg_call(c, (const char(*)[DBG_NAME_LEN])names, num, isbool, 1, call, 200, why);
}

/* a template is one call of a fixed object: "Object.Path:Method(...)", letters, digits, '_' and '.' before the colon */
static int one_call(const char *t) {
    const char *colon = strchr(t, ':'), *paren = strchr(t, '(');
    if (!colon || !paren || paren < colon || colon == t) return 0;
    for (const char *p = t; p < colon; p++)
        if (!((*p >= 'a' && *p <= 'z') || (*p >= 'A' && *p <= 'Z') || (*p >= '0' && *p <= '9') || *p == '_' || *p == '.')) return 0;
    return t[strlen(t) - 1] == ')' && !strchr(t, ';') && !strchr(t, '"') && !strchr(t, '\'') && !strstr(t, "--");
}

static void test_table(void) {
    CHECK(dbg_count() == 63);
    CHECK(dbg_find("heal_selected") && dbg_find("heal_selected")->arg == DBG_PERCENT);
    CHECK(!dbg_find("os.exit") && !dbg_find("") && !dbg_find("Heal_selected"));
    for (int i = 0; i < dbg_count(); i++) { /* every template is one call of a fixed object, nothing free */
        const DbgCommand *c = dbg_at(i);
        CHECK(one_call(c->tmpl));
        CHECK((c->arg == DBG_NO_ARG) == (strchr(c->tmpl, '{') == NULL));
        for (int j = 0; j < i; j++) CHECK(strcmp(dbg_at(j)->id, c->id) != 0);
    }
    CHECK(dbg_find("destroy_selected")->confirm && !dbg_find("heal_selected")->confirm);
    CHECK(dbg_find("script_console") && !strcmp(dbg_find("script_console")->tmpl, "Scripts:ToggleScriptConsole()"));
    CHECK(dbg_find("unlock_asset")->net && !dbg_find("tech_research_all")->net && dbg_find("tech_reset_all")->confirm);
}

/* a module's table after the game's (dbg_extend): found, listed and probed; a second copy of an id is refused */
static void test_extend(void) {
    static const DbgCommand more[] = {
        {"mod_start", "ModTable:Start(Area.Current.ID, {guid})", DBG_GUID, "guid", "", 0, 1},
        {"mod_dive", "ModTable:Dive()", DBG_NO_ARG, "", "", 0},
    };
    static const DbgCommand clash[] = {{"heal_selected", "ModTable:Heal()", DBG_NO_ARG, "", "", 0}};
    char call[200], cmd[16384], json[16384];
    const char *why;
    int before = dbg_count();
    CHECK(!dbg_find("mod_start") && !dbg_extend(NULL, 1) && !dbg_extend(more, 0));
    CHECK(!dbg_extend(clash, 1) && dbg_count() == before);
    CHECK(dbg_extend(more, 2) && dbg_count() == before + 2 && dbg_at(before + 1) == &more[1]);
    CHECK(!dbg_extend(more, 2)); /* its ids are in now */
    CHECK(dbg_find("mod_start") == &more[0] && dbg_find("mod_dive") == &more[1] && !dbg_at(before + 2));
    CHECK(call_of("mod_start", "guid", 8513, 0, call, &why) && !strcmp(call, "ModTable:Start(Area.Current.ID, 8513)"));
    CHECK(dbg_list_lua(cmd, sizeof cmd) && strstr(cmd, "p(\"mod_dive\", function() return ModTable.Dive end)"));
    CHECK(dbg_list_json(json, sizeof json, "mod_dive,1,-", "") > 0 && strstr(json, "\"mod_dive\":{\"available\":true,\"state\":null}") &&
          strstr(json, "\"mod_start\":{\"available\":false,\"state\":null}"));
}

static void test_values(void) {
    char call[200];
    const char *why;
    CHECK(call_of("ignore_building_costs", NULL, 0, 0, call, &why) && !strcmp(call, "Cheat.GlobalCheats:ToggleIgnoreBuildingCosts()"));
    CHECK(call_of("heal_selected", "percentage", 50, 0, call, &why) && !strcmp(call, "Cheats:HealSelectedObjects(50)"));
    CHECK(call_of("heal_selected", "percentage", 100, 0, call, &why) && !call_of("heal_selected", "percentage", 101, 0, call, &why));
    CHECK(!call_of("heal_selected", "percentage", -1, 0, call, &why) && !call_of("heal_selected", "percentage", 1.5, 0, call, &why));
    CHECK(!call_of("heal_selected", "percentage", 1, 1, call, &why) && !strcmp(why, "the value must be a whole number in range"));
    CHECK(!call_of("heal_selected", NULL, 0, 0, call, &why) && !strcmp(why, "a value is missing"));
    CHECK(!call_of("heal_selected", "amount", 5, 0, call, &why) && !strcmp(why, "a value the command does not take"));
    CHECK(!call_of("fps_view", "value", 1, 1, call, &why) && !strcmp(why, "a value the command does not take"));
    CHECK(call_of("invincible_selected", "value", 1, 1, call, &why) && !strcmp(call, "Cheats:SetSelectedObjectsInvincible(true)"));
    CHECK(call_of("invincible_selected", "value", 0, 1, call, &why) && strstr(call, "(false)"));
    CHECK(!call_of("invincible_selected", "value", 1, 0, call, &why) && !strcmp(why, "the value must be true or false"));
    CHECK(call_of("spawn_object", "guid", 1000000001.0, 0, call, &why) && !strcmp(call, "Cheats:SpawnGameObject(1000000001)"));
    CHECK(!call_of("spawn_object", "guid", 9.1e15, 0, call, &why) && !call_of("spawn_object", "guid", -5, 0, call, &why));
    {
        char names[2][DBG_NAME_LEN] = {"guid", "guid"};
        double num[2] = {1, 2};
        char isbool[2] = {0, 0};
        CHECK(!dbg_call(dbg_find("spawn_object"), (const char(*)[DBG_NAME_LEN])names, num, isbool, 2, call, 200, &why) &&
              !strcmp(why, "a value given twice"));
    }
}

static void test_lua(void) {
    char cmd[16384], call[200];
    const char *why;
    CHECK(call_of("heal_selected", "percentage", 50, 0, call, &why));
    CHECK(dbg_run_lua(call, cmd, sizeof cmd) && strstr(cmd, "pcall(function() Cheats:HealSelectedObjects(50) end)") && cmd[0] == '(');
    CHECK(!dbg_run_lua(call, cmd, 20));
    CHECK(dbg_state_lua(dbg_find("incidents"), cmd, sizeof cmd) && strstr(cmd, "return Cheat.GlobalCheats.IncidentsDisabled end"));
    CHECK(!dbg_state_lua(dbg_find("upgrade_check"), cmd, sizeof cmd) && !dbg_state_lua(dbg_find("heal_selected"), cmd, sizeof cmd));
    CHECK(dbg_list_lua(cmd, sizeof cmd) && strlen(cmd) < 12000 &&
          strstr(cmd, "p(\"ignore_threats\", function() return Cheat.GlobalCheats.ToggleIgnoreThreats end, "
                      "function() return Cheat.GlobalCheats.IgnoreThreats end)") &&
          strstr(cmd, "return Cheats:") == NULL && strstr(cmd, "p(\"destroy_selected\", function() return Cheats.DestroySelectedObjects end)") &&
          strstr(cmd, "p(\"monument_pause\", function() return Selection.Object.Monument.PauseUpgrade end)") &&
          strstr(cmd, "p(\"version_label\",") && strstr(cmd, "return table.concat(o, \";\") end)()"));
    CHECK(!dbg_list_lua(cmd, 500));
    CHECK(dbg_cheats_lua(cmd, sizeof cmd) && strstr(cmd, "Cheat.CheatNames"));
    CHECK(dbg_cheat_lua(cmd, sizeof cmd, "Show_All-1.0") && strstr(cmd, "Cheat:TriggerCheatByName(\"Show_All-1.0\")"));
    CHECK(!dbg_cheat_lua(cmd, sizeof cmd, "a\"); os.exit() --") && !dbg_cheat_lua(cmd, sizeof cmd, "") && !dbg_cheat_lua(cmd, sizeof cmd, "a b"));
}

static void test_answers(void) {
    char json[8192];
    const char *probe = "ignore_building_costs,1,0;incidents,1,1;heal_selected,0,-;unknown_id,1,1;fps_view,1,-";
    CHECK(dbg_state_parse("true") == 1 && dbg_state_parse("false") == 0 && dbg_state_parse("") == -1 && dbg_state_parse("nil") == -1);
    CHECK(dbg_list_json(json, sizeof json, probe, "Fast_Build;Give-Money;bad name;a\"b;") > 0);
    CHECK(strstr(json, "\"ignore_building_costs\":{\"available\":true,\"state\":false}") &&
          strstr(json, "\"incidents\":{\"available\":true,\"state\":true}") &&
          strstr(json, "\"heal_selected\":{\"available\":false,\"state\":null}") &&
          strstr(json, "\"fps_view\":{\"available\":true,\"state\":null}") && !strstr(json, "unknown_id"));
    CHECK(strstr(json, "\"unlock_all\":{\"available\":false,\"state\":null}")); /* not named by the probe: not available */
    CHECK(strstr(json, "\"cheats\":[\"Fast_Build\",\"Give-Money\"]")); /* an unsafe name is never sent back */
    CHECK(dbg_list_json(json, sizeof json, "", "") > 0 && strstr(json, "\"cheats\":[]"));
    CHECK(dbg_list_json(json, 100, probe, "") == -1);
    CHECK(dbg_cheat_listed("a;b;c", "b") && dbg_cheat_listed("a;b;c", "c") && dbg_cheat_listed("a", "a"));
    CHECK(!dbg_cheat_listed("a;bb;c", "b") && !dbg_cheat_listed("", "a") && !dbg_cheat_listed("ab", "a"));
    CHECK(dbg_state_json(json, sizeof json, 1) > 0 && !strcmp(json, "{\"state\":true}"));
    CHECK(dbg_state_json(json, sizeof json, -1) > 0 && !strcmp(json, "{}"));
}

int main(void) {
    test_table();
    test_values();
    test_lua();
    test_answers();
    test_extend(); /* last: it adds to the table */
    HOSTTEST_END("debug_test");
}
