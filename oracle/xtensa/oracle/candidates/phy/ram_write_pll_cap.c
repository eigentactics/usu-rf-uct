/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])

uint32_t ram_write_pll_cap(uint32_t cap)
{
    uint16_t c = (uint16_t)cap;

    SLOT(0x190, void (*)(uint32_t, uint32_t, uint32_t, uint32_t))(98, 1, 1, (uint8_t)c);
    SLOT(0x198, void (*)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t))(98, 1, 2, 4, 4, c >> 8);
    return c;
}
