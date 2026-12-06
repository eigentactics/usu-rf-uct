/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))
extern void ets_delay_us(uint32_t us);

void pwdet_tone_start(void)
{
    REG(0x60006040) |= 0x00040000;
    ets_delay_us(1);
    REG(0x6000e050) &= 0xfffffffd;
    REG(0x6000e050) |= 2;
    ets_delay_us(2);
    while (((REG(0x6000e050) >> 24) & 7) != 7) {
    }
    REG(0x60006040) &= 0xfffbffff;
}
