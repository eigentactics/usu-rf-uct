/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])

uint32_t rom_i2c_sar2_init_code(uint32_t code)
{
    uint16_t c = (uint16_t)code;

    SLOT(0x198, void (*)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t))(105, 0, 4, 3, 0, c >> 8);
    SLOT(0x190, void (*)(uint32_t, uint32_t, uint32_t, uint32_t))(105, 0, 3, (uint8_t)c);
    return c;
}
