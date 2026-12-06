/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))

uint32_t rfrx_sat_rst(uint32_t enable)
{
    uint8_t on = (uint8_t)enable;
    uint32_t value;

    REG(0x6001c068) = 1028;
    value = REG(0x6001c05c);
    if (on != 0) {
        REG(0x6001c05c) = value | 0xd1080000;
        REG(0x6001c05c) = (REG(0x6001c05c) & 0xfff80000) | 0x800;
    } else {
        REG(0x6001c05c) = value & 0x2ef7ffff;
        REG(0x6001c05c) = (REG(0x6001c05c) & 0xfff80000) | 1024;
    }
    return on;
}
