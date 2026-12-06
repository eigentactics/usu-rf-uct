/* Written by a Claude subagent (writer batch 2) from the pinned ESP32-S3 retail disassembly
 * of libphy.a phy_rx_cal.o .text.phy_2448m_spur_pwr. */
#include <stdint.h>

extern uint8_t phy_param[];
extern void **g_phyFuns;
extern int phy_printf(const char *format, ...);
extern void chip_v7_set_chan(uint32_t chan, uint32_t bw);
extern void phy_set_freq(uint32_t freq, uint32_t offset);
extern void start_tx_tone_step(uint32_t en, uint32_t step, uint32_t a, uint32_t b, uint32_t c,
                               uint32_t d);

#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
typedef void (*fn2_t)(uint32_t, uint32_t);
typedef int32_t (*db_fn)(int32_t value, int32_t mode);
typedef void (*fn1_t)(uint32_t);

#define TIMER_NOW   (*(volatile uint32_t *)0x60035000)
#define IQ_I0       (*(volatile uint32_t *)0x60006148)
#define IQ_Q0       (*(volatile uint32_t *)0x6000614c)
#define IQ_Q1       (*(volatile uint32_t *)0x60006150)
#define IQ_I1       (*(volatile uint32_t *)0x60006154)
#define IQ_PWR      (*(volatile uint32_t *)0x60006164)

void phy_2448m_spur_pwr(uint32_t print)
{
    uint32_t t0 = TIMER_NOW;
    uint8_t do_print;
    int32_t spur = 0;
    uint32_t best = 0;
    uint8_t i = 0;

    chip_v7_set_chan(7, 0);
    phy_set_freq(0x98b, 0);
    SLOT(64, fn2_t)(1, 54);
    do_print = (uint8_t)print;
    start_tx_tone_step(1, 128, 0, 0, 0, 0);

    for (;;) {
        int32_t si, sq, spur_db, ref_db;
        uint32_t ref;
        int64_t energy;

        SLOT(240, fn2_t)(1, 0xfff);
        si = (int32_t)IQ_I0;
        sq = (int32_t)IQ_Q0;
        sq -= (int32_t)IQ_Q1;
        si += (int32_t)IQ_I1;
        energy = (int64_t)si * si + (int64_t)sq * sq;
        spur_db = SLOT(0x104, db_fn)((int32_t)(energy >> 32) >> 6, 0);
        ref_db = SLOT(0x104, db_fn)((int32_t)IQ_PWR >> 9, 0);
        ref = (uint32_t)((ref_db + 8) >> 4);
        SLOT(244, fn1_t)(ref);
        if (ref < best || i == 0) {
            spur = (spur_db + 8) >> 4;
            best = ref;
        }
        if (best <= 24)
            break;
        i++;
        if (i == 10)
            break;
    }

    start_tx_tone_step(0, 128, 0, 0, 0, 0);
    SLOT(64, fn2_t)(0, 54);
    phy_param[727] = (uint8_t)spur;
    phy_param[728] = (uint8_t)best;
    if (do_print)
        phy_printf("i=%d,%d,%d,%d\n", i, TIMER_NOW - t0, spur, best);
}
