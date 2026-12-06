/* Written by a Claude subagent (writer batch 0) from the pinned ESP32-S3 retail disassembly
 * of libphy.a ram_iq_est_enable. */
#include <stdint.h>

#define REG(addr) (*(volatile uint32_t *)(addr))
extern uint32_t phy_param[];   /* word-aligned: halfword and word fields load at full width */
#define PP ((uint8_t *)phy_param)
extern void ets_delay_us(uint32_t us);
extern void phy_force_rx_gain_trig(void);

uint32_t ram_iq_est_enable(uint32_t unused, uint32_t window)
{
    uint16_t *count = (uint16_t *)&PP[0x2e0];
    uint16_t n;
    int changed = 0;

    (void)unused;
    *count = 0;
    REG(0x60006140) = (REG(0x60006140) & 0xf3ffffff) | 0x04000000;
    REG(0x60006144) = (REG(0x60006144) & 0xffe7ffff) | 0x00100000;
    REG(0x60006144) = (REG(0x60006144) & 0xfffe0003) | ((window & 0x7fff) << 2);
    REG(0x60006144) = REG(0x60006144) | 1;
    ets_delay_us(1);
    REG(0x60006144) = REG(0x60006144) | 2;
    phy_force_rx_gain_trig();
    n = *count;
    while ((REG(0x60006174) & 0x10000) == 0) {
        if (((REG(0x6001c08c) >> 12) & 0x7f) <= 69) {
            n++;
            changed = 1;
        }
    }
    if (changed)
        *count = n;
    return n;
}
