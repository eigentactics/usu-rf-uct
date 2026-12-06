/* COORDINATOR-AUTHORED SMOKE SOURCE (Claude, 2026-12-04).  Written from the pinned ESP32-S3 retail
 * disassembly to validate a fixture of the S3 grading harness; not a worker submission. */
#include <stdint.h>

extern uint32_t phy_param[];
#define PB ((uint8_t *)phy_param)
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern void txcal_debuge_mode(void);
extern void set_channel_rfpll_freq(uint32_t channel, uint32_t mode, uint32_t offset);
extern void pwdet_ref_code(uint32_t input);
extern void tx_pwctrl_init_cal(uint32_t mode, uint8_t *a, uint8_t *b, uint8_t *c);
extern void txcal_work_mode(void);

/* the retail body returns with a2 still holding an address inside the parameter block */
uint32_t tx_pwctrl_init(void)
{
    if (phy_param[72] & 0x00100000)
        return (uint32_t)phy_param;
    txcal_debuge_mode();
    set_channel_rfpll_freq(1, PB[243], 0);
    SLOT(0x100, void (*)(uint8_t *, uint32_t))(PB + 0x158, 1);
    pwdet_ref_code(80);
    PB[216] = 80;
    if ((PB[516] & 15) != 1)
        tx_pwctrl_init_cal(0, PB + 0x16f, PB + 0x175, PB + 0x172);
    txcal_work_mode();
    phy_param[72] |= 0x00100000;
    PB[498] = 11;
    return (uint32_t)(PB + 256);
}
