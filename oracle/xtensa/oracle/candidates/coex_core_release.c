/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to exercise the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint32_t coex_core_timer_idx_get(uint32_t event);
extern void coex_hw_timer_disable(uint32_t index);

int coex_core_release(uint32_t unused, uint32_t event)
{
    uint32_t index = coex_core_timer_idx_get(event);

    (void)unused;
    if (index == 255)
        return 0x102;
    coex_hw_timer_disable(index);
    return 0;
}
