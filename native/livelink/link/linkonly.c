/* The link helper's edition: the core alone, with the modules and tools of edition_modules.h (the link and the reload
   it brings up, and the parts of the tree that the build has); never a start mode. The helper library has an edition
   file of its own. */
#include "edition_modules.h"
#include "hlib.h"
#include "livelink.h"

#define DECLARE(name) void hlib_register_##name(void);
#define REGISTER(name) hlib_register_##name();
/* declared here, as the registers are: the edition says what is linked, and a smaller scope cuts the lines */
#define DECLARE_TOOL(name) void hlib_tool_##name(void);
#define CALL_TOOL(name) hlib_tool_##name();
MODULES(DECLARE)
TOOLS(DECLARE_TOOL)

static void register_modules(void) {
    MODULES(REGISTER)
}

/* the tools in the order they come up: the tour before the link, whose welcome lists it; the reload after the link */
static void register_tools(void) {
    TOOLS(CALL_TOOL)
}

static const HlibEdition k_edition = {.name = "link", .link_only = 1, .register_modules = register_modules,
                                      .register_tools = register_tools};

const HlibEdition *hlib_edition(void) { return &k_edition; }
