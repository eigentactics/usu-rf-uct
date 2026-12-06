/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to exercise the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint8_t coex_schm_env[64] __attribute__((aligned(4)));   /* round 12: its real alignment, so 16/32-bit fields keep retail's access width */
extern int coex_schm_lock(void);
extern int coex_schm_unlock(void);

const uint8_t *coex_schm_curr_phase_get(void)
{
    const uint8_t *phase = 0;

    if (coex_schm_lock() != 0)
        return 0;
    const uint8_t *scheme = *(const uint8_t *const *)coex_schm_env;
    uint8_t index = coex_schm_env[4];
    if (scheme != 0 && index < scheme[0])
        phase = scheme + 2 + 4 * index;
    coex_schm_unlock();
    return phase;
}
