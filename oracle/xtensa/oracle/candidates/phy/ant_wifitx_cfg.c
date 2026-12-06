/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))

uint32_t ant_wifitx_cfg(uint32_t a, uint32_t b)
{
    uint32_t kept;

    REG(0x600060b0) = (REG(0x600060b0) & 0xffff00ff) | ((uint32_t)(uint8_t)a << 8);
    kept = REG(0x600060b0) & 0xff00ffff;
    REG(0x600060b0) = kept | ((uint32_t)(uint8_t)b << 16);
    return kept;
}
