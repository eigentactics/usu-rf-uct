/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))
extern void ets_delay_us(uint32_t us);

/* the retail body leaves a2 alone: the result register still holds the first argument register */
uint32_t ram_phy_dis_hw_set_freq(uint32_t a)
{
    REG(0x6000e0c4) |= 0x02000000;
    ets_delay_us(2);
    return a;
}
