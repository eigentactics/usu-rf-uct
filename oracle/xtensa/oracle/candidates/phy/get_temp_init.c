/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern uint16_t phy_param[];

/* the retail body leaves a2 alone: the result register still holds the first argument register */
uint32_t get_temp_init(uint32_t a, uint32_t flag)
{
    const uint8_t *bytes = (const uint8_t *)phy_param;
    uint16_t code, reference;

    SLOT(0x258, void (*)(void))();
    if (bytes[516] == 17) {
        phy_param[261] = phy_param[259];
    } else if ((uint8_t)flag != 0) {
        phy_param[261] = phy_param[73];
    }
    code = phy_param[261];
    reference = phy_param[73];
    phy_param[354] = code;
    phy_param[355] = reference;
    phy_param[75] = code;
    phy_param[74] = reference;
    return a;
}
