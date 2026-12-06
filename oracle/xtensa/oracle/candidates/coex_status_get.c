/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to exercise the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint32_t coex_schm_status_bitmap_get(void);
extern uint32_t coex_core_status_get(void);

uint32_t coex_status_get(uint8_t mask)
{
    uint32_t bitmap = coex_schm_status_bitmap_get();

    if ((~(uint32_t)mask & bitmap) == 0)
        return 0;
    return coex_core_status_get();
}
