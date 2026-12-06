/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern void ant_wifitx_cfg(uint32_t a, uint32_t b);
extern void ant_bttx_cfg(uint32_t a);

uint32_t ant_tx_cfg(uint32_t a)
{
    uint8_t x = (uint8_t)a;

    ant_wifitx_cfg(x, x);
    ant_bttx_cfg(x);
    return x;
}
