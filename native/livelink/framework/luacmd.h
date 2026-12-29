/* Run a Lua command string the way a key binding does (the script manager's command path, source 2): the one caller
   of the engine's command runner. Only from the UI thread, outside a script call (queue it and run at the frame's
   end); the strings are the module's own fixed ones, never text from a peer. */
#ifndef HLIB_LUACMD_H
#define HLIB_LUACMD_H

/* 1 when the runner was called and the script did not raise an error; text (cap bytes, may be NULL) gets the result's text,
   "" when it has none or the script raised an error (0 then, and hlib_lua_error names the message). */
int hlib_lua_run(const char *cmd, char *text, int cap);
/* the message of the Lua error the last hlib_lua_run of this thread ended with, NULL when it had none */
const char *hlib_lua_error(void);
/* 1 after a fault in the runner: every later run is refused for the session (hlib_lua_error says so) */
int hlib_lua_poisoned(void);
/* An archived script file through the engine's file runner (source 2; run_target is that runner's target id, which the caller
   resolves), guarded as hlib_lua_run is: 1 when it ran without a script error. */
int hlib_lua_run_file(int run_target, const char *path);
/* 1 when every target the runner needs matched this build (it only reads what a resolve found: resolve them first) */
int hlib_lua_run_ok(void);
/* the runner's targets, for a caller that resolves its own before the live link does (the early bring-up) */
const int *hlib_lua_run_targets(int *n);
/* the targets a result's text is read back through: without them every command's text is "" */
const int *hlib_lua_text_targets(int *n);

#endif
