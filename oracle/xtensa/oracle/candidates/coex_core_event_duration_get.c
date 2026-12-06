/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to exercise the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint32_t g_coex_param[5];

int coex_core_event_duration_get(uint32_t event, uint32_t *duration)
{
    uint32_t slot;

    if (duration == 0)
        return -1;
    switch (event) {
    case 4: slot = 0; break;
    case 7: slot = 1; break;
    case 9: slot = 2; break;
    case 39: slot = 3; break;
    case 40: slot = 4; break;
    default:
        *duration = 0;
        return -1;
    }
    *duration = g_coex_param[slot];
    return 0;
}
