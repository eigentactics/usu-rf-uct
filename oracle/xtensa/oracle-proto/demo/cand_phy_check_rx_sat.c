#include <stdint.h>
#define REG(a) (*(volatile uint32_t *)(a))
extern void **g_phyFuns;
extern uint8_t phy_param[];
extern void phy_force_rx_gain_trig(void);
extern void ets_delay_us(uint32_t us);
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
void phy_check_rx_sat(void)
{
    uint16_t gain[4] = {0x100, 0x100, 0x100, 0x100};
    uint16_t low = 0;
    SLOT(0x1b0, void (*)(void))();
    SLOT(0x1c0, void (*)(uint32_t))(0);
    SLOT(0x1cc, void (*)(uint16_t *))(gain);
    phy_force_rx_gain_trig();
    ets_delay_us(5);
    for (int i = 0; i < 100; i++) {
        if (((REG(0x6001c08c) >> 12) & 0x7f) <= 69) {
            low++;
        }
    }
    if (low) {
        phy_param[0x2da] = 1;
    }
    SLOT(0x1b4, void (*)(void))();
}
