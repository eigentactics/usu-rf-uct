/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])

uint32_t read_pll_cap(void)
{
    uint32_t low = SLOT(0x188, uint32_t (*)(uint32_t, uint32_t, uint32_t))(98, 1, 5);
    uint32_t high = SLOT(0x194, uint32_t (*)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t))(98, 1, 7, 2, 2);

    return (uint16_t)((high << 8) + low);
}
