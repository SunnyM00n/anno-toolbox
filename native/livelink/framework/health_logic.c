/* The health component's hit, pure: health_logic.h. */
#include "health_logic.h"
#include "targets.h"

#include <string.h>

/* the owner is the record's first field (build117.h) */
void hh_damage_record(unsigned char *rec, const HlibHit *hit) {
    memset(rec, 0, T_DMGREC_SIZE);
    memcpy(rec, &hit->owner, 4);
    memcpy(rec + T_OFF_DMGREC_ATTACKER, &hit->actor, 8);
    memcpy(rec + T_OFF_DMGREC_X, &hit->x, 4);
    memcpy(rec + T_OFF_DMGREC_X + 4, &hit->z, 4);
    memcpy(rec + T_OFF_DMGREC_SOURCE, &hit->source, 2);
}
