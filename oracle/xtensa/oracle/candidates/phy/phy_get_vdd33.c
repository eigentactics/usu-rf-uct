/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
typedef void (*mask_fn)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);
extern uint32_t get_bias_ref_code(void);
typedef void (*force_fn)(uint32_t, uint32_t, uint32_t);

uint32_t phy_get_vdd33(void)
{
    uint32_t reference = get_bias_ref_code();
    uint32_t code, result;

    SLOT(0x1b0, void (*)(void))();
    SLOT(0x1a8, force_fn)(4, 1, 2);
    SLOT(0x198, mask_fn)(107, 0, 9, 7, 7, 1);
    code = SLOT(0x12c, uint32_t (*)(uint32_t))(3);
    result = code;
    if (reference != 0) {
        result = (uint16_t)((int32_t)((code * 15) << 8) / (int32_t)reference);
    }
    SLOT(0x198, mask_fn)(107, 0, 9, 7, 7, 0);
    SLOT(0x1a8, force_fn)(4, 1, 0);
    SLOT(0x1b4, void (*)(void))();
    return result;
}
