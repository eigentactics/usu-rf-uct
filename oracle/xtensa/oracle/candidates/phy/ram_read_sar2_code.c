/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])

uint32_t ram_read_sar2_code(void)
{
    uint16_t out[2];

    SLOT(0x120, void (*)(void))();
    SLOT(0x124, void (*)(uint16_t *))(out);
    return out[1];
}
