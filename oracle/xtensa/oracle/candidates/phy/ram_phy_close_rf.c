/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint8_t phy_param[];
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern void bias_reg_set(uint32_t value);

void ram_phy_close_rf(void)
{
    phy_param[675] = 1;
    if (phy_param[674] == 0) {
        SLOT(0x258, void (*)(void))();
    }
    SLOT(0xd4, void (*)(void))();
    bias_reg_set(0);
    SLOT(0x190, void (*)(uint32_t, uint32_t, uint32_t, uint32_t))(103, 0, 2, 6);
    SLOT(0x240, void (*)(uint32_t))(1);
    SLOT(0x204, void (*)(void))();
}
