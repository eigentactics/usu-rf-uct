/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))

uint32_t phy_set_cca_cnt(uint32_t count, uint32_t enable)
{
    uint32_t value = (REG(0x6001d058) & 0xf8000000) | (count & 0x07ffffff);

    REG(0x6001d058) = value;
    if ((uint8_t)enable != 0) {
        value = REG(0x6001d058) | 0x18000000;
        REG(0x6001d058) = value;
    }
    return value;
}
