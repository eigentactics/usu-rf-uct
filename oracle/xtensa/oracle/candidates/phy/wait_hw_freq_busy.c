/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint32_t wait_freq_set_busy(void);
extern void ets_delay_us(uint32_t us);

void wait_hw_freq_busy(void)
{
    if (wait_freq_set_busy() != 0) {
        ets_delay_us(50);
    }
}
