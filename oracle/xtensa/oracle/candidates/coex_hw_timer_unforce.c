/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))

void coex_hw_timer_unforce(uint32_t index)
{
    uint32_t control = ((uint8_t)index + 0x0c006a15u) << 3;

    REG(control) &= 0xefffffffu;
}
