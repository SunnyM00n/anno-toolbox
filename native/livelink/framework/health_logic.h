/* The health component's hit, the pure part (engine_object.c hlib_health_hit is the engine side): the damage record the
   engine's AddDamage reads, laid out as build117.h says. No engine call; framework_test.c runs it. */
#ifndef HLIB_HEALTH_LOGIC_H
#define HLIB_HEALTH_LOGIC_H

#include "hlib.h"

/* the record of a hit, T_DMGREC_SIZE bytes: owner, actor, where and source; every other byte 0 */
void hh_damage_record(unsigned char *rec, const HlibHit *hit);

#endif
