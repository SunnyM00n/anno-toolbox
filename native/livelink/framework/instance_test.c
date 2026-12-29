/* Host test of the second-instance decision (instance_logic.c): another process holds the mutex, no name, no mutex,
   and the line it logs. build.cmd test. Start at main. */
#include "instance_logic.h"
#include <string.h>
#include "hosttest.h"

static const char *s_asked;

static int mutex_held(const char *name) {
    s_asked = name;
    return 0 == strcmp(name, "held");
}

static int no_mutex(const char *name) {
    s_asked = name;
    return 0;
}

static void test_decision(void) {
    CHECK(ins_is_second(mutex_held, "held"));
    CHECK(0 == strcmp(s_asked, "held"));
    CHECK(!ins_is_second(mutex_held, "other")); /* a mutex of another name is not the game's */
    CHECK(!ins_is_second(no_mutex, "held"));    /* the first instance: no mutex yet */
    s_asked = NULL;
    CHECK(!ins_is_second(mutex_held, NULL) && !ins_is_second(mutex_held, "")); /* a game without the guard */
    CHECK(s_asked == NULL);                                                    /* and nothing was opened */
    CHECK(!ins_is_second(NULL, "held"));
}

static void test_line(void) {
    char buf[200], tiny[8];
    int n = ins_line(buf, (int)sizeof(buf), 4242);
    CHECK(n == (int)strlen(buf) && n > 20);
    CHECK(strstr(buf, "second instance (process 4242)") && strstr(buf, "nothing was written"));
    CHECK(n >= 2 && buf[n - 2] == '\r' && buf[n - 1] == '\n');
    n = ins_line(tiny, (int)sizeof(tiny), 1);
    CHECK(n == 7 && tiny[7] == 0); /* cut to fit, ended */
    CHECK(0 == ins_line(NULL, 10, 1) && 0 == ins_line(buf, 0, 1));
}

int main(void) {
    test_decision();
    test_line();
    HOSTTEST_END("instance_test");
}
