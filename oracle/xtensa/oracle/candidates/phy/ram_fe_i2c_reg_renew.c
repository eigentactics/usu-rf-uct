/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))
extern uint8_t phy_param[];
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern void btbb_wifi_bb_cfg2(void);

/* the retail body leaves a2 alone: the result register still holds the first argument register */
uint32_t ram_fe_i2c_reg_renew(uint32_t a)
{
    REG(0x6000e058) = (REG(0x6000e058) & 0xffffff00) | 100;
    REG(0x6000e060) = (REG(0x6000e060) & 0xffff00ff) | 0x5000;
    REG(0x60006000) |= 0x04000000;
    REG(0x60006000) |= 0x08000000;
    REG(0x6000e048) = (REG(0x6000e048) & 0xfffe000f) | 0x0001fe00;
    REG(0x600060fc) = (REG(0x600060fc) & 0xffff00ff) | 0xc800;
    btbb_wifi_bb_cfg2();
    SLOT(0x190, void (*)(uint32_t, uint32_t, uint32_t, uint32_t))(102, 0, 5, phy_param[673]);
    return a;
}
