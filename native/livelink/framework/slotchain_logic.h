/* Pure: a class table's slot that other hooks may wrap too (a third party's overlay), chained so that no two hooks
   call each other for ever. Our wrapper goes in once and keeps what the slot held (next) and the slot owner's own
   function (real). A first entry on a thread calls next; a re-entry on the same thread means that another hook took our
   wrapper as its original after we took it as ours, so it calls real and the chain ends in the owner whatever the
   order of the hooks. An owner's function that starts with a jump out of its module is patched in place, and then
   real leads back into the other hook too: such a slot is left alone. hooks.c places it (hlib_slot_chain_wrap),
   hooks_test.c covers it. C and C++ alike. */
#ifndef HLIB_SLOTCHAIN_LOGIC_H
#define HLIB_SLOTCHAIN_LOGIC_H

#include <stdint.h>
#include <string.h>

typedef struct {
    void *volatile next;    /* what the slot held when it was wrapped: the next hook, or the owner's own function */
    void *volatile real;    /* the slot owner's own function: what a re-entry calls */
    volatile int reentered; /* 1 once a re-entry was seen (another hook leads back to ours) */
} HlibSlotChain;

enum { HLIB_CHAIN_WRAP, HLIB_CHAIN_OURS, HLIB_CHAIN_NO_OWNER, HLIB_CHAIN_PATCHED };

/* The decision for a slot that holds current, mine our wrapper and real the owner's function (NULL unknown);
   patched is 1 when real starts with a jump out of the owner's module (patched in place). WRAP sets next and real, and the caller then
   puts mine in. OURS when the slot holds mine or the chain was wrapped before: a second wrap would take a hook that
   leads back to us as next. NO_OWNER and PATCHED leave the slot alone. */
static int hlib_slot_chain_plan(HlibSlotChain *c, void *current, void *mine, void *real, int patched) {
    if (current == mine || c->next) return HLIB_CHAIN_OURS;
    if (!current || !real || real == mine) return HLIB_CHAIN_NO_OWNER;
    if (patched) return HLIB_CHAIN_PATCHED;
    c->real = real;
    c->reentered = 0;
    c->next = current;
    return HLIB_CHAIN_WRAP;
}

/* The function this entry calls, each entry paired with hlib_slot_chain_leave; depth is the thread's own counter */
static void *hlib_slot_chain_enter(HlibSlotChain *c, int *depth) {
    if (!(*depth)++) return c->next;
    c->reentered = 1;
    return c->real;
}

/* 1 when the entry that ends was the thread's first (the one that observes) */
static int hlib_slot_chain_leave(int *depth) { return --*depth == 0; }

/* The call between enter and leave: the leave runs when the call ends by an exception too, so a fault or a C++ exception
   through next never leaves the thread's depth up (which would send every later entry to real). The first form
   discards leave's answer, the second stores it in first. */
#define HLIB_SLOT_VIA(depth, ...)               \
    __try {                                     \
        __VA_ARGS__;                            \
    } __finally {                               \
        hlib_slot_chain_leave(depth);           \
    }
#define HLIB_SLOT_VIA_FIRST(depth, first, ...)  \
    __try {                                     \
        __VA_ARGS__;                            \
    } __finally {                               \
        (first) = hlib_slot_chain_leave(depth); \
    }

#define HLIB_CHAIN_HOPS 8 /* jumps followed from a function's first byte; a longer run counts as unreadable [I] */

/* Where code that starts with a jump goes on: the shapes a hook writer puts at a function's start (jmp rel32, jmp rel8,
   jmp [rip+disp32], mov rax or r11 to an address then jmp to it) are followed. The first byte that is not one of them,
   or NULL after HLIB_CHAIN_HOPS jumps. The caller guards the reads (hooks.c). */
static const unsigned char *hlib_slot_chain_landing(const unsigned char *at) {
    for (int hop = 0; at && hop <= HLIB_CHAIN_HOPS; hop++) {
        const unsigned char *to = NULL;
        int32_t rel;
        if (at[0] == 0xE9) {
            memcpy(&rel, at + 1, sizeof rel);
            to = at + 5 + rel;
        } else if (at[0] == 0xEB) {
            to = at + 2 + (signed char)at[1];
        } else if (at[0] == 0xFF && at[1] == 0x25) {
            memcpy(&rel, at + 2, sizeof rel);
            memcpy((void *)&to, at + 6 + rel, sizeof to);
        } else if (at[0] == 0x48 && at[1] == 0xB8 && at[10] == 0xFF && at[11] == 0xE0) {
            memcpy((void *)&to, at + 2, sizeof to);
        } else if (at[0] == 0x49 && at[1] == 0xBB && at[10] == 0x41 && at[11] == 0xFF && at[12] == 0xE3) {
            memcpy((void *)&to, at + 2, sizeof to);
        } else {
            return at;
        }
        at = to;
    }
    return NULL;
}

#endif
