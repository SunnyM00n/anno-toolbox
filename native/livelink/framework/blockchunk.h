/* The usual save chunk of a module (blockchunk.c): one byte block of its state. */
#ifndef HLIB_BLOCKCHUNK_H
#define HLIB_BLOCKCHUNK_H

#include "hlib.h"

/* The usual chunk: one byte block of a module's state. The module fills one HlibBlock and its two chunk callbacks call
   hlib_block_save / hlib_block_load, which take the module's lock while it runs (blockchunk.c). chunk and version are
   the registration's (a newer chunk is refused); save returns a malloc'd block or NULL; load returns the entry count,
   below 0 when the block is damaged (damaged says what then happens); before and after (may be NULL) run around a
   load that found a block; keys are the module's session keys, which a load notes. */
typedef struct {
    const char *chunk, *name, *noun, *damaged, *save_site, *load_site;
    int version;
    HlibLock *lock;
    int (*running)(void);
    uint8_t *(*save)(size_t *len);
    int (*load)(const uint8_t *data, uint32_t len);
    void (*before)(void);
    void (*after)(void);
    void **keys;
    int nkeys;
} HlibBlock;
void hlib_block_save(const HlibBlock *b, HlibSaver *sv);
void hlib_block_load(const HlibBlock *b, HlibSaver *sv, int version);

#endif
