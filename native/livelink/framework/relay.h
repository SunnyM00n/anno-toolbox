/* The relay of an entry hook: the stolen opening bytes of a function, then a jump back behind them. A
   relative call that ends the stolen bytes is rewritten to call the same target through a pointer slot,
   because the relay lives far from the image. No dependency, so the host test runs it on real machine code. */
#ifndef HLIB_RELAY_H
#define HLIB_RELAY_H

#include <string.h>

#define HLIB_RELAY_SIZE 64
#define HLIB_REDIRECT_WIDTH 14 /* an absolute jump through an inline pointer */
#define HLIB_RELAY_CALL_END(call_off) ((call_off) + 7 + HLIB_REDIRECT_WIDTH) /* a call relay's code end */

/* 1 when a relay can be built for a prefix of `stolen` bytes whose call (if any) is at call_off: the redirect fits in
   the prefix, a call ends inside it, and the jump behind the call stays below the call's pointer slot (pad + 40) */
#define HLIB_RELAY_SLOT 40
static int hlib_relay_fits(int stolen, int call_off) {
    if (stolen < HLIB_REDIRECT_WIDTH || stolen > 32) return 0;
    if (!call_off) return stolen + HLIB_REDIRECT_WIDTH <= HLIB_RELAY_SIZE;
    return call_off > 0 && call_off + 5 <= stolen && HLIB_RELAY_CALL_END(call_off) <= HLIB_RELAY_SLOT;
}

/* A small x64 length decoder over prologue shapes: the length of the instruction at p, 0 for one it does not know.
   riprel: it addresses memory by its own position; rel: it is a relative branch. Either kind cannot be copied. */
static int hlib_x64_len(const unsigned char *p, int max, int *riprel, int *rel) {
    int i = 0, rex = 0, imm = 0, modrm = 0, opsize16 = 0;
    *riprel = *rel = 0;
    for (; i < max && (p[i] == 0x66 || p[i] == 0xF2 || p[i] == 0xF3 || p[i] == 0x2E || p[i] == 0x3E || p[i] == 0x64 ||
                       p[i] == 0x65 || p[i] == 0xF0); i++)
        if (p[i] == 0x66) opsize16 = 1;
    if (i < max && (p[i] & 0xF0) == 0x40) rex = p[i++];
    if (i >= max) return 0;
    unsigned char op = p[i++];
    if (op == 0xC5 || op == 0xC4) { /* a VEX prefix (2 / 3 bytes), then an opcode with a modrm and no immediate */
        i += op == 0xC5 ? 1 : 2;
        if (i >= max) return 0;
        i++;
        modrm = 1;
    } else if (op == 0x0F) {
        if (i >= max) return 0;
        unsigned char o2 = p[i++];
        if (o2 >= 0x80 && o2 <= 0x8F) {
            *rel = 1;
            return i + 4;
        }
        if (o2 == 0x05 || o2 == 0xA2) return i;
        if (o2 == 0x1F || o2 == 0x1E || (o2 >= 0x10 && o2 <= 0x17) || (o2 >= 0x28 && o2 <= 0x2F) || (o2 >= 0x40 && o2 <= 0x4F) ||
            (o2 >= 0x90 && o2 <= 0x9F) || o2 == 0xAF || o2 == 0xB6 || o2 == 0xB7 || o2 == 0xBE || o2 == 0xBF || o2 == 0xD6 ||
            o2 == 0xEF || o2 == 0x6F || o2 == 0x7F || o2 == 0x6E || o2 == 0x7E || o2 == 0x54 || o2 == 0x57 || o2 == 0xD4 || o2 == 0x11)
            modrm = 1;
        else
            return 0;
    } else if ((op < 0x40 && (op & 7) < 4) || op == 0x63 || (op >= 0x84 && op <= 0x8B) || op == 0x8D || op == 0x8F ||
               op == 0xFE || op == 0xFF || (op >= 0xD0 && op <= 0xD3)) {
        modrm = 1;
    } else if (op == 0x69 || op == 0x81 || op == 0xC7) {
        modrm = 1, imm = opsize16 ? 2 : 4;
    } else if (op == 0x6B || op == 0x80 || op == 0x83 || op == 0xC0 || op == 0xC1 || op == 0xC6) {
        modrm = 1, imm = 1;
    } else if (op == 0xF6 || op == 0xF7) {
        if (i >= max) return 0;
        modrm = 1, imm = ((p[i] >> 3) & 7) < 2 ? (op == 0xF6 ? 1 : opsize16 ? 2 : 4) : 0;
    } else if ((op >= 0x50 && op <= 0x5F) || (op >= 0x90 && op <= 0x99) || op == 0xC3 || op == 0xCC) {
        return i;
    } else if (op < 0x40 && (op & 7) == 4) {
        return i + 1;
    } else if (op < 0x40 && (op & 7) == 5) {
        return i + 4;
    } else if (op == 0x6A || op == 0xA8 || (op >= 0xB0 && op <= 0xB7)) {
        return i + 1;
    } else if (op == 0x68 || op == 0xA9) {
        return i + (opsize16 ? 2 : 4);
    } else if (op >= 0xB8 && op <= 0xBF) {
        return i + ((rex & 8) ? 8 : opsize16 ? 2 : 4);
    } else if (op == 0xE8 || op == 0xE9) {
        *rel = 1;
        return i + 4;
    } else if (op == 0xEB || (op >= 0x70 && op <= 0x7F) || (op >= 0xE0 && op <= 0xE3)) {
        *rel = 1;
        return i + 1;
    } else {
        return 0;
    }
    if (i >= max) return 0;
    unsigned char m = p[i++], mod = m >> 6, rm = m & 7;
    /* FF /2../5: a call or a jump through a register or memory, which leaves the copy */
    if (op == 0xFF && ((m >> 3) & 7) >= 2 && ((m >> 3) & 7) <= 5) *rel = 1;
    if (mod != 3 && rm == 4) {
        if (i >= max) return 0;
        unsigned char sib = p[i++];
        if (mod == 0 && (sib & 7) == 5) i += 4;
    }
    if (mod == 0 && rm == 5) *riprel = 1, i += 4;
    else if (mod == 1) i += 1;
    else if (mod == 2) i += 4;
    return i + imm;
}

/* the bytes of whole, movable instructions at p that make room for a redirect: 0 when the opening has none (an
   instruction that is not known or cannot be copied, or a function that ends before it) */
static int hlib_movable_prefix(const unsigned char *p) {
    int n = 0;
    while (n < HLIB_REDIRECT_WIDTH) {
        int riprel, rel, len = hlib_x64_len(p + n, 16, &riprel, &rel);
        if (!len || riprel || rel || p[n] == 0xC3 || p[n] == 0xCC) return 0;
        n += len;
    }
    return n;
}

static void hlib_abs_jump(unsigned char *at, void *to) {
    at[0] = 0xFF;
    at[1] = 0x25;
    at[2] = at[3] = at[4] = at[5] = 0; /* jmp [rip+0] */
    memcpy(at + 6, &to, sizeof(to));
}

/* pad: HLIB_RELAY_SIZE writable bytes; site: the function; stolen: bytes taken (a whole-instruction
   prefix); call_off: offset of an E8 call ending the prefix, 0 = none */
static void hlib_build_relay(unsigned char *pad, const unsigned char *site, int stolen, int call_off) {
    if (!call_off) {
        memcpy(pad, site, (size_t)stolen);
        hlib_abs_jump(pad + stolen, (void *)(site + stolen));
        return;
    }
    int rel;
    memcpy(&rel, site + call_off + 1, sizeof(rel));
    unsigned char *slot = pad + HLIB_RELAY_SLOT;
    const unsigned char *target = site + call_off + 5 + rel;
    memcpy(pad, site, (size_t)call_off);
    memcpy(slot, &target, sizeof(target));
    pad[call_off] = 0xFF;
    pad[call_off + 1] = 0x15; /* call [rip+disp] */
    int disp = (int)(slot - (pad + call_off + 6));
    memcpy(pad + call_off + 2, &disp, sizeof(disp));
    /* a nop where the call returns: the unwinder takes a jmp [rip] there for a tail-call epilogue and would
       not undo the stolen pushes (HLIB_RELAY_CALL_END) */
    pad[call_off + 6] = 0x90;
    hlib_abs_jump(pad + call_off + 7, (void *)(site + stolen));
}

/* Unwind data of a relay whose stolen bytes end in a call (call_off): while the callee runs the relay is a frame,
   and an exception thrown there is dispatched through it. Without unwind data the unwinder would take the stolen
   pushes for the return address. The function's own codes up to the call describe the relay exactly (the same
   bytes); handlers, chained data and epilog codes are left out. ui: the function's UNWIND_INFO; out:
   HLIB_UNWIND_SIZE bytes. 0 when the function's data cannot be used (chained). */
#define HLIB_UNWIND_SIZE 64

static int hlib_unwind_slots(unsigned char op, unsigned char info) {
    if (op == 1) return info ? 3 : 2;  /* alloc large */
    if (op == 4 || op == 8) return 2;  /* save nonvol, save xmm128 */
    if (op == 5 || op == 9) return 3;  /* their far forms */
    return 1;
}

static int hlib_relay_unwind(unsigned char *out, const unsigned char *ui, int call_off) {
    int count = ui[2], kept = 0, fp = 0;
    if ((ui[0] >> 3) & 4) return 0; /* chained */
    for (int i = 0; i < count;) {
        unsigned char off = ui[4 + 2 * i], op = ui[5 + 2 * i] & 0xf, info = ui[5 + 2 * i] >> 4;
        int n = op == 6 ? 1 : hlib_unwind_slots(op, info); /* 6: a version 2 epilog code */
        if (op != 6 && off <= call_off && 4 + 2 * (kept + n) <= HLIB_UNWIND_SIZE) {
            memcpy(out + 4 + 2 * kept, ui + 4 + 2 * i, (size_t)(2 * n));
            kept += n;
            fp |= op == 3; /* the frame register is set */
        }
        i += n;
    }
    out[0] = 1; /* version 1, no handler */
    out[1] = (unsigned char)(ui[1] < call_off ? ui[1] : call_off);
    out[2] = (unsigned char)kept;
    out[3] = fp ? ui[3] : 0;
    return 1;
}

#endif
