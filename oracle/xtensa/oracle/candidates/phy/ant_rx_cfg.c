/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern void ant_wifirx_cfg(uint32_t a, uint32_t b, uint32_t c);
extern void ant_btrx_cfg(uint32_t a, uint32_t b, uint32_t c);

uint32_t ant_rx_cfg(uint32_t a, uint32_t b, uint32_t c)
{
    uint8_t x = (uint8_t)a, y = (uint8_t)b, z = (uint8_t)c;

    ant_wifirx_cfg(x, y, z);
    ant_btrx_cfg(x, y, z);
    return x;
}
