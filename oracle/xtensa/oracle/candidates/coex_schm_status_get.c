/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to exercise the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint8_t coex_schm_env[64] __attribute__((aligned(4)));   /* round 12: its real alignment, so 16/32-bit fields keep retail's access width */
extern int coex_schm_lock(void);
extern int coex_schm_unlock(void);

uint32_t coex_schm_status_get(uint32_t which)
{
    uint32_t value = 0;

    if (coex_schm_lock() != 0)
        return 0;
    switch (which) {
    case 0: value = *(const uint16_t *)(coex_schm_env + 6); break;
    case 1: value = *(const uint16_t *)(coex_schm_env + 8); break;
    case 2: value = *(const uint16_t *)(coex_schm_env + 10); break;
    default: break;
    }
    coex_schm_unlock();
    return value;
}
