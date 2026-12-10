/* The link helper's edition: the core alone, with the link, the reload it brings up, no other module; never a start
   mode. The helper library has an edition file of its own. */
#include "hlib.h"
#include "livelink.h"

void hlib_register_live_link(void);
void hlib_register_live_reload(void);
/* declared here, as the registers are: the edition says what is linked, and a smaller one cuts the lines */

static void register_modules(void) {
    hlib_register_live_link();
    hlib_register_live_reload();
}

/* the tools in the order they come up: the reload after the link */
static void register_tools(void) {
    hlib_tool_live_link();
    hlib_tool_live_reload();
}

static const HlibEdition k_edition = {.name = "link", .link_only = 1, .register_modules = register_modules,
                                      .register_tools = register_tools};

const HlibEdition *hlib_edition(void) { return &k_edition; }
