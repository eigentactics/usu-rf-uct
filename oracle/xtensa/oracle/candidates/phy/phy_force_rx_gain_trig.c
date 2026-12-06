/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))
extern void ets_delay_us(uint32_t us);

void phy_force_rx_gain_trig(void)
{
    if (REG(0x60006104) & 1) {
        REG(0x6001c02c) = (REG(0x6001c02c) & 0x00ffffff) | 0x46000000;
        REG(0x6001c02c) |= 0x00800000;
        ets_delay_us(1);
        REG(0x6001c02c) &= 0xff7fffff;
    }
}
