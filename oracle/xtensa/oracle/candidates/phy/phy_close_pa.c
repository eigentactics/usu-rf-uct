/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))

uint32_t phy_close_pa(uint32_t close)
{
    uint8_t on = (uint8_t)close;

    if (on != 0) {
        REG(0x60006110) = (REG(0x60006110) & 0xfffff3ff) | 0x800;
        REG(0x6000610c) &= 0xfffffffb;
        REG(0x6000610c) &= 0xffffffef;
    } else {
        REG(0x6000610c) |= 4;
        REG(0x6000610c) |= 16;
        REG(0x60006110) &= 0xfffff3ff;
    }
    return on;
}
