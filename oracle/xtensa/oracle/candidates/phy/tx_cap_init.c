/* Written by a Claude subagent (writer batch 6) from the ESP32-S3 retail disassembly of
 * libphy.a phy_tx_cal.o .text.tx_cap_init. */
#include <stdint.h>

extern uint8_t phy_param[] __attribute__((aligned(4)));   /* round 12: its real alignment, so 16/32-bit fields keep retail's access width */
extern void **g_phyFuns;
extern uint8_t rodata_CSWTCH_87[];   /* retail static storage: .rodata.CSWTCH$87 (3 bytes) */
extern void txcal_debuge_mode(void);
extern void txcal_work_mode(void);
extern void set_channel_rfpll_freq(int32_t chan, uint32_t a, uint32_t b);
extern uint32_t get_power_atten(uint32_t rate, int32_t pwr, uint32_t a, uint32_t b, uint32_t c);
extern uint32_t rfcal_txcap(uint32_t rate, uint32_t atten, uint32_t a, uint8_t *out);
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
typedef void (*mask_fn)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);

#define PHY_PARAM_WORD(off) (*(uint32_t *)(phy_param + (off)))

void tx_cap_init(void)
{
    uint32_t i;
    uint8_t atten = 80;

    if (PHY_PARAM_WORD(0x120) & 0x00040000)
        return;

    txcal_debuge_mode();
    i = 0;
    do {
        set_channel_rfpll_freq((int8_t)rodata_CSWTCH_87[i], phy_param[243], 0);
        SLOT(0x198, mask_fn)(107, 0, 1, 3, 0, 10);
        SLOT(0x198, mask_fn)(107, 0, 2, 3, 0, 13);
        SLOT(0x198, mask_fn)(107, 0, 2, 7, 4, 4);
        if (i == 0)
            atten = (uint8_t)get_power_atten(128, (int8_t)atten, 40, 224, 0);
        rfcal_txcap(128, atten, 0, phy_param + 0x158 + i * 3);
        i++;
    } while (i != 3);
    txcal_work_mode();
    PHY_PARAM_WORD(0x120) |= 0x00040000;
}
