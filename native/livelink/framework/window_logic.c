/* The game window's pick, pure part (window_logic.h). */
#include "window_logic.h"

int gw_pick(const GwWindow *w, int n, int largest) {
    int best = -1;
    for (int i = 0; i < n; i++) {
        if (!w[i].visible) continue;
        if (!largest && !w[i].owned && w[i].titled) return i;
        if (largest && (best < 0 || w[i].width * w[i].height > w[best].width * w[best].height)) best = i;
    }
    return best;
}
