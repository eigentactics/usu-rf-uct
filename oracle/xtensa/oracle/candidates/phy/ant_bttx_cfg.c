/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))

uint32_t ant_bttx_cfg(uint32_t a)
{
    uint8_t x = (uint8_t)a;
    uint32_t value;

    REG(0x600060b4) = (REG(0x600060b4) & 0x00ffffff) | ((uint32_t)x << 24);
    value = (REG(0x600060b8) & 0xffffff00) | x;
    REG(0x600060b8) = value;
    return value;
}
