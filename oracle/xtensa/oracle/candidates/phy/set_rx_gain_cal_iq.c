/* Written by a Claude subagent (writer batch 3) from the pinned ESP32-S3 retail disassembly of
 * libphy.a phy_rx_cal.o .text.set_rx_gain_cal_iq. */
#include <stdint.h>
#include <string.h>

#define REG(a) (*(volatile uint32_t *)(a))

extern uint8_t phy_param[] __attribute__((aligned(4)));   /* round 12: its real alignment, so 16/32-bit fields keep retail's access width */
typedef uint16_t __attribute__((may_alias)) half_t;
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
extern uint8_t rodata[];   /* retail static storage: .rodata (rodata, 34 bytes) */
extern uint32_t txiq_set_reg(int32_t value, uint32_t selector);
extern void pbus_rx_dco_cal(uint32_t period, uint16_t *dco, uint32_t n, uint32_t a, uint32_t b);
extern void start_tx_tone_step(uint32_t a, int32_t b, uint32_t c, uint32_t d, uint32_t e, uint32_t f);
extern void stop_tx_tone(uint32_t mode);
extern int phy_printf(const char *fmt, ...);
extern uint32_t get_rfcal_rxiq_data(int32_t tone, uint32_t att, uint32_t debug);

void set_rx_gain_cal_iq(uint32_t save_restore, uint32_t tone, uint32_t output_addr, uint32_t debug)
{
    uint8_t sr = (uint8_t)save_restore;
    int16_t tone16 = (int16_t)tone;
    uint8_t dbg = (uint8_t)debug;
    uint16_t *out = (uint16_t *)output_addr;
    uint8_t bb_table[7];
    uint8_t rf_table[5];
    uint16_t dco[2];
    uint32_t saved = 0;
    uint32_t iq, amp, phase;
    uint32_t j;

    memcpy(bb_table, rodata, 7);
    memcpy(rf_table, rodata + 7, 5);

    if (sr != 0) {
        saved = SLOT(0x194, uint32_t (*)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t))(103, 0, 3, 2, 2);
        SLOT(0x198, void (*)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t))(103, 0, 3, 2, 2, 0);
    }
    SLOT(0x24, void (*)(uint32_t))(1);
    SLOT(0x48, void (*)(uint32_t))(1);
    SLOT(0x44, void (*)(uint32_t))(1);

    REG(0x6000607c) = REG(0x6000607c) | 0x08000000;
    REG(0x6000607c) = REG(0x6000607c) & 0xefffffff;
    REG(0x6000607c) = REG(0x6000607c) & 0xffffefff;

    iq = *(half_t *)(phy_param + 0x14c);
    amp = (iq >> 6) & 0x1f;
    if ((int32_t)amp > 15)
        amp = (uint8_t)(amp - 32);
    phase = iq & 0x3f;
    if ((int32_t)phase > 31)
        phase = (uint8_t)(phase - 64);
    txiq_set_reg((int8_t)amp, 1);
    txiq_set_reg((int8_t)phase, 0);

    dco[0] = 0x100;
    dco[1] = 0x100;

    for (j = 0; j != 2; j++) {
        uint32_t rf = rf_table[j] + 128;
        uint8_t idx = (uint8_t)(j + 2);
        uint8_t count = 4;
        int32_t att = 24;
        uint32_t bb;

        do {
            int32_t pwr;

            bb = bb_table[(int8_t)idx];
            SLOT(0x1c, void (*)(uint32_t, uint32_t, uint32_t))(bb, 0x104, rf);
            pbus_rx_dco_cal(4000, dco, 10, 0, 0);
            SLOT(0x1a8, void (*)(uint32_t, uint32_t, uint32_t))(1, 1, 0x1f1);
            SLOT(0x1a8, void (*)(uint32_t, uint32_t, uint32_t))(1, 1, 0x1f9);
            start_tx_tone_step(1, tone16, (uint8_t)att, 0, 0, 0);
            SLOT(0xf0, void (*)(uint32_t, uint32_t))(1, 0x3ff);
            pwr = (int32_t)REG(0x60006164) >> 7;
            if (dbg != 0) {
                uint32_t rftx = SLOT(0x1ac, uint32_t (*)(uint32_t, uint32_t))(5, 1);
                uint32_t bbg = SLOT(0x1ac, uint32_t (*)(uint32_t, uint32_t))(1, 2);
                int32_t dc_i = (int32_t)REG(0x6000615c) >> 16;
                int32_t dc_q = (int32_t)REG(0x60006160) >> 16;

                phy_printf("total_pwr=%ld, min=%ld, max=%ld, rftx=0x%x, bb=0x%x, att=%d, dc_i=%d, dc_q=%d\n",
                           pwr, 0x4000, 0x20000, rftx, bbg, att, dc_i, dc_q);
            }
            SLOT(0xf4, void (*)(void))();
            stop_tx_tone(1);

            if (pwr > 0x20000) {
                if ((int8_t)idx < 6)
                    idx = (uint8_t)(idx + 1);
                else
                    att = (int16_t)(att + 20);
            } else if (pwr > 0x3fff) {
                break;
            } else {
                if ((int8_t)idx >= 1)
                    idx = (uint8_t)(idx - 1);
                else
                    att = (int16_t)(att - 20);
            }
            if (att > 120)
                att = 120;
            if (att < 0)
                att = 0;
            count = (uint8_t)(count - 1);
        } while (count != 0);

        if (dbg != 0)
            phy_printf("rxiq: rftx=0x%x, rfrx=x%x, att=%d, bb=0x%x, %d, %d\n", bb, 0x104, att, rf, j, 2);
        *out++ = (uint16_t)get_rfcal_rxiq_data(tone16, (uint8_t)att, dbg);
    }

    if (sr != 0)
        SLOT(0x198, void (*)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t))(103, 0, 3, 2, 2, saved);
    SLOT(0x24, void (*)(uint32_t))(0);
    REG(0x6000607c) = REG(0x6000607c) | 0x10000000;
    REG(0x6000607c) = REG(0x6000607c) | 0x1000;
}
