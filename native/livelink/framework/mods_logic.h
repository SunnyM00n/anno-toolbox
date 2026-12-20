/* The mods index's pure parts (mods.c; `library.documents`): which names the walk enters and indexes, the index
   table that is built anew and swapped, and the branch's data place (the folders the walk reads and the name of its
   main document), read from the branch record. No engine or Windows call; mods_test.c covers it. */
#ifndef HLIB_MODS_LOGIC_H
#define HLIB_MODS_LOGIC_H

#include <stddef.h>

/* an exact name, or "*tail" for every name ending in tail; case-insensitive */
int mds_name_matches(const char *file, const char *pattern);
/* the walk's rules: an entry of a folder depth levels down taken (no "." name; at depth 0 no "-" name, which the
   game's loader skips too; a folder only above MDS_MAX_DEPTH), and a file indexed (assets.xml and every .json) */
#define MDS_MAX_DEPTH 12
int mds_walk_enters(const char *name, int depth, int is_dir);
int mds_is_indexed(const char *name);

/* The index: the files of interest in walk order, an assets.xml with its text while it is kept. A rebuild fills a new
   table and the reader's lock only covers the swap. */
typedef struct {
    char *path, *name; /* name points into path */
    char *text;        /* kept text (the engine side's reader), 0 none */
    size_t len;
    const char *game;  /* a table in the branch's archives: its game path (in path's allocation), 0 a file on disk */
} MdsFile;
typedef struct {
    MdsFile *f;
    int n, cap;
} MdsIndex;
/* a copy of path with its name name_at bytes in; the new entry, 0 when memory ran out (the table untouched) */
MdsFile *mds_index_add(MdsIndex *x, const char *path, int name_at);
/* A table read through the game: game, a path below root, is shown to the modules as label + '\' + the rest with '\'
   (a mod's file seen from its folder); 0 when game is not below root or memory ran out */
MdsFile *mds_index_add_game(MdsIndex *x, const char *label, const char *root, const char *game);
/* the entry whose shown path is path, -1 none */
int mds_index_find(const MdsIndex *x, const char *path);
/* the next entry from index from on whose name matches pattern, -1 none */
int mds_index_next(const MdsIndex *x, const char *pattern, int from);
/* every path and kept text freed (free_text the text's own free, 0 when none was kept); the table empty */
void mds_index_free(MdsIndex *x, void (*free_text)(char *));

/* The branch's data place. folders: under the game's Documents folder, in walk order ("mods" today; later the
   branch's own); main_document: the document the registry and the modules read their rules from, by file name;
   addon_document: a second document of the same kind (the add-on's tables, a branch with the add-on names it; empty
   none), read after the main one. */
#define MDS_FOLDERS 4
#define MDS_FOLDER_CAP 96
#define MDS_NAME_CAP 64
#define MDS_DEFAULT_FOLDER "mods"
typedef struct {
    char folders[MDS_FOLDERS][MDS_FOLDER_CAP];
    int folder_count;
    char main_document[MDS_NAME_CAP];
    char addon_document[MDS_NAME_CAP];
} MdsPlace;
/* the place without a branch record: MDS_DEFAULT_FOLDER, and document as the main one (the edition's; 0 none) */
void mds_place_default(MdsPlace *p, const char *document);
/* a folder the place may name: relative, no "..", no drive or stream colon, no leading separator, printable ASCII */
int mds_folder_ok(const char *rel);
/* a document name: a plain file name (no separator, no "..") ending in .json */
int mds_document_name_ok(const char *name);
/* The place from a branch record (its top-level "library" object, its "documents": {"folders": [...], "main_document":
   "..."}); a field left out keeps the default. 1 the record names the place, 0 it does not (the default), -1 a field
   is malformed or refused (the default, *why says which). */
int mds_place_from_record(const char *text, size_t len, const char *document, MdsPlace *out, const char **why);
/* "mods; main document <name>" for the log; its length */
int mds_place_text(const MdsPlace *p, char *out, int cap);
int mds_place_equal(const MdsPlace *a, const MdsPlace *b);

/* The branch's names: the record's library.table_prefix (an identifier its script tables are published under) and
   library.save_prefix (what its save blocks' names begin with; it is written into saves). A field left out keeps the
   edition's. 1 the record names one, 0 none (the edition's), -1 refused (the edition's, *why says which). */
#define MDS_TABLE_PREFIX_CAP 24
#define MDS_SAVE_PREFIX_CAP 16
typedef struct {
    char table_prefix[MDS_TABLE_PREFIX_CAP];
    char save_prefix[MDS_SAVE_PREFIX_CAP];
} MdsNames;
int mds_names_from_record(const char *text, size_t len, const char *table_prefix, const char *save_prefix, MdsNames *out,
                          const char **why);

/* the value of a top-level member of the record's "library" object, 0 none; its end in *end (config_logic.c too) */
const char *mds_library_member(const char *text, size_t len, const char *key, const char **end);

#endif
