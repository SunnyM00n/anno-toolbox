/* Host test of the game setup's property reader (gamesetup_logic.c). build.cmd test. */
#include "gamesetup_logic.h"
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "hosttest.h"

/* the game setup's property instance as the engine lays it out: 16-bit enum indices at the Reflect offsets */
static void test_gamesetup(void) {
    unsigned char prop[0xc8] = {0};
    prop[0x10] = 3;  /* DifficultyLevel: Hard */
    prop[0x20] = 2;  /* Incidents: Hard */
    prop[0x26] = 0;  /* ContractCooldown: Often */
    prop[0xb0] = 1;  /* VolcanoEruptionActive: the second choice */
    prop[0x32] = 0xff, prop[0x33] = 0xff; /* a value that is no small index */
    CHECK(gs_pick(prop, GS_DIFFICULTY) == 3 && gs_pick(prop, GS_INCIDENTS) == 2 && gs_pick(prop, GS_VOLCANO_ACTIVE) == 1);
    CHECK(gs_pick(prop, GS_START_CREDITS) == -1 && gs_pick(NULL, GS_INCIDENTS) == -1 && gs_pick(prop, GS_COUNT) == -1);
    CHECK(gs_incident_level(0) == 0 && gs_incident_level(2) == 2 && gs_incident_level(3) == -1 && gs_incident_level(-1) == -1);
    CHECK(!strcmp(gs_level_name(GS_INCIDENTS, 1), "Medium") && !strcmp(gs_level_name(GS_DIFFICULTY, 4), "VeryHard"));
    CHECK(!strcmp(gs_level_name(GS_RAW_MATERIAL, 1), "?") && !strcmp(gs_field_name(GS_CONTRACT_COOLDOWN), "ContractCooldown"));
}

int main(void) {
    test_gamesetup();
    HOSTTEST_END("gamesetup_test");
}
