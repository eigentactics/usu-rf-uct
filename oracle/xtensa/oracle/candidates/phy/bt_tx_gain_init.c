/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint8_t phy_param[];
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern void bt_txdc_cal(void);
extern void bt_txiq_cal(void);
extern void bt_tx_pwctrl_init(void);
extern void bt_txpwr_freq(uint8_t *table);

void bt_tx_gain_init(void)
{
    bt_txdc_cal();
    bt_txiq_cal();
    bt_tx_pwctrl_init();
    SLOT(0x270, void (*)(uint32_t))(0);
    bt_txpwr_freq(phy_param + 0x179);
}
