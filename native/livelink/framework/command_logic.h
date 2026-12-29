/* Whether hlib_command_send (events.c) may write the lockstep buffer. The buffer belongs to the session context of
   the thread, behind the engine's own lane check, and has no lock: a thread that is off its session's lane gets no
   buffer and sends nothing. Pure; framework_test.c covers it. */
#ifndef HLIB_COMMAND_LOGIC_H
#define HLIB_COMMAND_LOGIC_H

enum { HLIB_CMD_OK, HLIB_CMD_NO_CARRIER, HLIB_CMD_OFF_LANE, HLIB_CMD_NO_TARGETS };

/* the buffer's owner as the engine's getter gave it (0: no context, or not on the lane), the carrier layer in place, the
   engine's append functions resolved */
static __inline int hlib_command_gate(const void *owner, int carrier, int targets) {
    if (!carrier) return HLIB_CMD_NO_CARRIER;
    if (!targets) return HLIB_CMD_NO_TARGETS;
    return owner ? HLIB_CMD_OK : HLIB_CMD_OFF_LANE;
}

#endif
