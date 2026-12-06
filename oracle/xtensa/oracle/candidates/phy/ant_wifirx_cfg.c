/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))

/* the retail body returns what it kept of the last register */
uint32_t ant_wifirx_cfg(uint32_t a, uint32_t b, uint32_t c)
{
    uint8_t x = (uint8_t)b, y = (uint8_t)c;
    uint32_t kept;

    REG(0x6001c11c) = ((a & 1) << 1) | (REG(0x6001c11c) & 0xfffffffd);
    REG(0x600060b0) = (REG(0x600060b0) & 0x00ffffff) | ((uint32_t)x << 24);
    REG(0x600060b4) = (REG(0x600060b4) & 0xffffff00) | x;
    REG(0x600060b4) = (REG(0x600060b4) & 0xffff00ff) | ((uint32_t)y << 8);
    kept = REG(0x600060b4) & 0xff00ffff;
    REG(0x600060b4) = kept | ((uint32_t)y << 16);
    return kept;
}
