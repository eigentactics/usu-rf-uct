/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint32_t phy_param[];
#define PB ((uint8_t *)phy_param)
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern void ram_phy_wakeup_init(void);
extern void get_rf_freq_init(void);

void phy_wakeup_init(void)
{
    ram_phy_wakeup_init();
    if (phy_param[72] & 32)
        return;
    get_rf_freq_init();
    SLOT(0xcc, void (*)(uint32_t))(PB[498]);
    phy_param[72] |= 32;
}
