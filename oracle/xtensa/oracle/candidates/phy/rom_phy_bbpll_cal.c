/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))

uint32_t rom_phy_bbpll_cal(uint32_t enable)
{
    uint8_t on = (uint8_t)enable;

    REG(0x6000e040) = (REG(0x6000e040) & ~12u) | (on != 0 ? 8 : 4);
    return on;
}
