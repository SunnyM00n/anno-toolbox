/* The helper library's layers around engine calls and its last-resort patches. hlib.h includes this file at its
   end; it uses the core's types. */
#ifndef HLIB_LAYERS_H
#define HLIB_LAYERS_H

#include "hlib.h"

/* Layers around engine calls (layer.c). A layer is our function with the target's signature that runs around 117's
   own: it calls *next (the next layer inside, or the original) exactly once and adjusts the inputs before or the
   result after. Several modules may layer one target: a later layer sits inside the earlier ones. A layer that may
   leave the original out declares so (REPLACES: it answers instead; SKIPS: the work is not done), with why and the
   route planned instead; the registry logs and lists every such declaration at start. A batch is all or nothing. */
typedef enum {
    HLIB_BEFORE = 1, /* reads or adjusts the inputs, then calls the original */
    HLIB_AFTER,      /* calls the original, then reads or adjusts (narrows) its result */
    HLIB_AROUND,     /* both, e.g. a scope set for the call and put back */
    HLIB_REPLACES,   /* may answer without the original (declared) */
    HLIB_SKIPS       /* may leave the original's work out (declared) */
} HlibLayerKind;
typedef struct {
    int target;      /* targets.h id */
    int kind;        /* HlibLayerKind */
    void *fn;        /* our function with the target's signature */
    void **next;     /* receives what fn calls on */
    const char *why; /* REPLACES / SKIPS: when, and the planned layer route; else 0 */
} HlibLayer;
int hlib_layers(const char *owner, const HlibLayer *layers, int count); /* 1 placed */
/* The same for a target that is a 5-byte jump thunk of ordinary code (its row's bytes `e9` + rel32): the first layer
   re-points the thunk, a later one is spliced in behind it like any layer; undone when the library unloads. */
int hlib_thunk_layer(const char *owner, const HlibLayer *layer);
/* Layers on slots of class tables, where the game's own table is the extension point: no code byte changes. A batch (up
   to 64) of one kind, all or nothing: every slot must hold the function at expected_rva, else none is redirected. fn
   goes into the slot and *next receives what it held. Recorded, reported and withdrawn with its module like the other
   layers; a later hook of the slot chain on one of them knows the table's own function. 1 placed. */
typedef struct {
    int table;             /* targets.h id of the table */
    unsigned offset;       /* the slot's byte offset in it */
    uint32_t expected_rva; /* the function that must sit there */
    void *fn;              /* our function with the slot's signature */
    void **next;           /* receives what fn calls on */
} HlibSlotLayer;
int hlib_slot_layers(const char *owner, int kind, const char *why, const HlibSlotLayer *slots, int count);
/* The last resort, a patch inside 117's code where no entry layer can reach: a jump to our code over a target's
   recorded run (whole instructions; back = the first byte after), or bytes at an offset into targets. Recorded like
   the layers, with the kind of their effect on 117's work; low update stability. */
typedef struct {
    int target, offset;
    const void *bytes;
    int n;
} HlibPatch;
int hlib_site_jump(const char *owner, int target, int kind, void *to, void **back, const char *why);
int hlib_site_bytes(const char *owner, const HlibPatch *patches, int count, int kind, const char *why);
/* A patch site's own code counts one run of its target (the live target check, target_check=live; otherwise it does nothing). */
void hlib_hit(int target);

#endif
