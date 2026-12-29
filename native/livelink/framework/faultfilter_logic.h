/* What the library's exception guard does with an exception code: a fault is handled, what belongs to somebody else
   passes on. hlib_fault_filter (core.c), the guard (guard.c) and the library's guarded reads use it. */
#ifndef HLIB_FAULTFILTER_LOGIC_H
#define HLIB_FAULTFILTER_LOGIC_H

#include <windows.h>

static __inline int hlib_fault_verdict(unsigned long code) {
    switch (code) {
    case 0xE06D7363u: /* a C++ exception: the script engine's errors travel so, its own handler takes them */
    case 0x40010006u: /* debug output (narrow, wide) and a thread name for the debugger: notices, not faults */
    case 0x4001000Au:
    case 0x406D1388u:
    case 0x80000001u: /* a guard page's first touch: passed on: the guard belongs to whoever set it; the system has already cleared the flag */
    case 0xC00000FDu: /* a stack overflow: the guard page is not reset by a handler here, so it passes on (the game's own) */
        return EXCEPTION_CONTINUE_SEARCH;
    }
    return EXCEPTION_EXECUTE_HANDLER;
}

#endif
