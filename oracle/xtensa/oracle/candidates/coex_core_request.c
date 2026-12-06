/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to exercise the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint8_t coex_pti_tab[43];
extern uint32_t coex_core_timer_idx_get(uint32_t event);
extern void coex_hw_timer_set(uint32_t index, uint32_t mode, uint32_t pti, uint32_t delay, uint32_t duration);
extern void coex_hw_timer_enable(uint32_t index);

int coex_core_request(uint32_t mode, uint32_t event, uint32_t delay, uint32_t duration)
{
    uint32_t index = coex_core_timer_idx_get(event);

    if (index == 255)
        return 0x102;
    coex_hw_timer_set(index, (uint8_t)mode, coex_pti_tab[event], delay, duration);
    coex_hw_timer_enable(index);
    return 0;
}
