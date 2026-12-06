/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
typedef void (*mask_fn)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);

uint32_t get_bias_ref_code(void)
{
    uint32_t code;

    SLOT(0x198, mask_fn)(106, 0, 2, 1, 1, 1);
    SLOT(0x198, mask_fn)(106, 0, 7, 3, 2, 1);
    code = SLOT(0x12c, uint32_t (*)(uint32_t))(3);
    SLOT(0x198, mask_fn)(106, 0, 2, 1, 1, 0);
    SLOT(0x198, mask_fn)(106, 0, 7, 3, 2, 0);
    return code;
}
