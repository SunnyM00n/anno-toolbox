/* The live link's pipe and the file that tells a client where it is (livelink_session.c). */
#ifndef HLIB_LIVELINK_SESSION_H
#define HLIB_LIVELINK_SESSION_H

#include <windows.h>

/* the one instance of the pipe, open to the account that runs the game only; INVALID_HANDLE_VALUE when it cannot */
HANDLE lls_open_pipe(const char *name);
/* The session file's text (len bytes, nothing for len 0 or less) written whole into %LOCALAPPDATA%; path (MAX_PATH)
   gets its place, which the caller deletes at the end. 0 when it cannot. */
int lls_write_session(wchar_t *path, const char *text, int len);

#endif
