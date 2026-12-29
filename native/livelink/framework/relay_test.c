/* Host test of the entry hooks' relays (relay.h) on real machine code, an exception included. build.cmd test. */
#include "relay.h"
#include <stdio.h>
#include <string.h>
#include <windows.h>
#include "hosttest.h"

/* test word [rax], imm: F7 /0 takes a 4-byte immediate, 2 under the 66 prefix; F6 /0 one byte */
static void decoder_tests(void) {
    int rip, rel;
    CHECK(hlib_x64_len((const unsigned char *)"\xF7\x00\x01\x02\x03\x04", 6, &rip, &rel) == 6);
    CHECK(hlib_x64_len((const unsigned char *)"\x66\xF7\x00\x01\x02\x03", 6, &rip, &rel) == 5);
    CHECK(hlib_x64_len((const unsigned char *)"\xF6\x00\x01\x02", 4, &rip, &rel) == 3);
}

/* ---- hook relays, on real machine code ---- */
static void relay_tests(void) {
    unsigned char *mem = (unsigned char *)VirtualAlloc(NULL, 0x1000, MEM_COMMIT | MEM_RESERVE, PAGE_EXECUTE_READWRITE);
    CHECK(mem != NULL);
    if (!mem) return;
    /* helper: mov eax, 40 ; ret */
    unsigned char *helper = mem + 0x100;
    helper[0] = 0xB8;
    *(int *)(helper + 1) = 40;
    helper[5] = 0xC3;
    /* function: 12 nops, call helper, add eax, 1 ; ret */
    unsigned char *f = mem;
    memset(f, 0x90, 12);
    f[12] = 0xE8;
    *(int *)(f + 13) = (int)(helper - (f + 17));
    f[17] = 0x83;
    f[18] = 0xC0;
    f[19] = 0x01;
    f[20] = 0xC3;
    CHECK(((int (*)(void))f)() == 41);
    unsigned char *pad = mem + 0x200;
    hlib_build_relay(pad, f, 17, 12); /* the stolen bytes end in the relative call */
    CHECK(((int (*)(void))pad)() == 41);
    /* a plain prefix: mov eax, 7 ; 11 nops ; add eax, 2 ; ret */
    unsigned char *g = mem + 0x300;
    g[0] = 0xB8;
    *(int *)(g + 1) = 7;
    memset(g + 5, 0x90, 11);
    g[16] = 0x83;
    g[17] = 0xC0;
    g[18] = 0x02;
    g[19] = 0xC3;
    unsigned char *pad2 = mem + 0x400;
    hlib_build_relay(pad2, g, 16, 0);
    CHECK(((int (*)(void))pad2)() == 9);
    /* an exception in the callee of a relayed call unwinds through the relay: push rbp ; sub rsp, 0x20 ;
       call a helper that reads address 0 */
    unsigned char *bad = mem + 0x500, *h = mem + 0x600, *pad3 = mem + 0x700, *ui = mem + 0x800, *ru = mem + 0x900;
    memcpy(h, "\x48\x8b\x04\x25\x00\x00\x00\x00\xc3", 9); /* mov rax, [0] ; ret */
    memcpy(bad, "\x55\x48\x83\xec\x20\xe8", 6);
    *(int *)(bad + 6) = (int)(h - (bad + 10));
    memcpy(bad + 10, "\x48\x83\xc4\x20\x5d\xc3", 6);
    /* the function's own codes as the compiler writes them, plus a code past the call the relay must drop */
    memcpy(ui, "\x01\x05\x03\x00" "\x0c\x02" "\x05\x32" "\x01\x50", 10);
    CHECK(hlib_relay_unwind(ru, ui, 5) && ru[2] == 2 && ru[1] == 5 && ru[4] == 5 && ru[6] == 1);
    hlib_build_relay(pad3, bad, 10, 5);
    RUNTIME_FUNCTION rf = {0x700, 0x700 + HLIB_RELAY_CALL_END(5), 0x900};
    CHECK(RtlAddFunctionTable(&rf, 1, (DWORD64)mem));
    int caught = 0;
    __try {
        ((void (*)(void))pad3)();
    } __except (GetExceptionCode() == EXCEPTION_ACCESS_VIOLATION) {
        caught = 1;
    }
    CHECK(caught);
    RtlDeleteFunctionTable(&rf);
    VirtualFree(mem, 0, MEM_RELEASE);
}

int main(void) {
    decoder_tests();
    relay_tests();
    HOSTTEST_END("relay_test");
}
