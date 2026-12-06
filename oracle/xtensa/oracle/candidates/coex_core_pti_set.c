/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to exercise the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint8_t coex_pti_tab[43];

int coex_core_pti_set(uint32_t event, uint8_t pti)
{
    if (event > 42 || pti > 15)
        return 0x102;
    coex_pti_tab[event] = pti;
    return 0;
}
