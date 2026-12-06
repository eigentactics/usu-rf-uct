/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint32_t phy_param[];
#define PB ((uint8_t *)phy_param)
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])

/* the retail body returns the last value it tested: the chip byte minus 1, or the zero mode */
uint32_t bias_reg_set(uint32_t mode)
{
    uint32_t chip;

    if ((uint8_t)mode == 0) {
        SLOT(0x190, void (*)(uint32_t, uint32_t, uint32_t, uint32_t))(106, 0, 0, 119);
        SLOT(0x190, void (*)(uint32_t, uint32_t, uint32_t, uint32_t))(106, 0, 1, 119);
        return 0;
    }
    SLOT(0x190, void (*)(uint32_t, uint32_t, uint32_t, uint32_t))(106, 0, 0, 252);
    chip = (uint32_t)PB[525] - 1;
    SLOT(0x190, void (*)(uint32_t, uint32_t, uint32_t, uint32_t))(106, 0, 1, chip ? 124 : 127);
    return chip;
}
