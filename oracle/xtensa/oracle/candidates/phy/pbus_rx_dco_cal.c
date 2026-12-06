/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* Written by a Claude subagent (writer batch 1, 2026-12-05) from the pinned ESP32-S3 retail
 * disassembly of libphy.a phy_rx_cal.o .text.pbus_rx_dco_cal. */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
#define ABS SLOT(0xec, int32_t (*)(int32_t))
#define MEASURE SLOT(0xf8, void (*)(uint32_t, uint32_t, int32_t *))
#define PBUS_SET SLOT(0x1a8, void (*)(uint32_t, uint32_t, uint32_t))
#define PBUS_GET SLOT(0x1ac, uint32_t (*)(uint32_t, uint32_t))

extern void ets_delay_us(uint32_t us);
extern int phy_printf(const char *fmt, ...);
extern uint8_t rodata_dco_gain_coarse_4340[];

static uint8_t popcount8(uint32_t x)
{
    uint8_t n = 0;
    while (x) {
        n = (uint8_t)(n + (x & 1));
        x >>= 1;
    }
    return n;
}

static int32_t clamp_code(int32_t v)
{
    if (v > 0x3fe)
        v = 0x3fe;
    if (v < 0)
        v = 0;
    return v;
}

/* Two-stage RX DC offset calibration over the I/Q DCO codes at `settings_addr` (two int16 per
 * stage).  Stage 0 starts from the stored codes and steps by the coarse gain table; stage 1
 * starts from 0x100 and steps by a fixed fine gain.  A stage stops when both measured offsets
 * are within the threshold or after its iteration budget (12, then 4). */
void pbus_rx_dco_cal(uint32_t selector, uint32_t settings_addr, uint32_t delay_us, uint32_t stage_log,
                     uint32_t sample_log)
{
    uint16_t sel = (uint16_t)selector;
    uint16_t dly = (uint16_t)delay_us;
    int16_t *set = (int16_t *)settings_addr;
    uint8_t slog = (uint8_t)stage_log;
    uint8_t plog = (uint8_t)sample_log;
    /* Retail measures into sp+16 and keeps the bit total as a word at sp+32 (sp+24..31 unused);
     * the measurement routine sees that memory through its pointer, so the frame is kept. */
    struct {
        int32_t m[2];
        uint32_t unused[2];
        uint32_t total;
    } f;
    int32_t *m = f.m;
    int32_t prev0 = 0, prev1 = 0;
    uint32_t r, cidx, fshift, stage, iters;
    uint8_t pop_hi, pop_lo, total, thr2, cshift0, n;
    int32_t thr, i, q;

    r = PBUS_GET(1, 2);
    pop_hi = popcount8(r & 0x30);
    pop_lo = popcount8(r & 0xf);
    cidx = (r >> 6) & 0xff;
    total = (uint8_t)(pop_hi + pop_lo);
    f.total = total;
    PBUS_SET(2, 2, 0x100);
    PBUS_SET(3, 2, 0x100);

    thr = total < 3 ? 5 : 15;
    fshift = (pop_lo ? (uint8_t)(pop_lo + 5) : 4) + 2;
    thr2 = total >= 4 ? 5 : 2;
    cshift0 = (uint8_t)(total + 6);

    for (stage = 0;; ) {
        iters = 4;
        i = 0x200;
        q = 0x200;
        if (stage == 0) {
            i = (int16_t)(set[0] << 1);
            q = (int16_t)(set[1] << 1);
            iters = 12;
        }
        n = 0;
        for (;;) {
            int32_t c;

            c = (i + 1) >> 1;
            set[0] = (int16_t)c;
            PBUS_SET(2, stage + 1, (uint16_t)c);
            c = (q + 1) >> 1;
            set[1] = (int16_t)c;
            PBUS_SET(3, stage + 1, (uint16_t)c);
            ets_delay_us(dly);
            MEASURE(1, sel, m);
            if (plog) {
                phy_printf(" (%d,%d) ", (int32_t)set[0], (int32_t)set[1]);
                phy_printf("%d,%d ", m[0], m[1]);
            }
            if (!(ABS(m[0]) > thr) && !(ABS(m[1]) > thr)) {
                iters = n;
                break;
            }
            if (n == 0) {
                prev0 = m[0];
                prev1 = m[1];
            }
            if (stage == 0) {
                uint8_t sh = cshift0;
                uint32_t coarse;

                if (ABS(m[0]) > thr) {
                    int32_t d = ABS(m[0] - prev0);
                    if (ABS(m[0] * 3 / 2) < d)
                        sh = (uint8_t)(total + 7);
                    coarse = rodata_dco_gain_coarse_4340[cidx];
                    i = (int16_t)(i - ((int32_t)(coarse * (uint32_t)m[0] * 6u) >> (sh + 2)));
                }
                if (ABS(m[1]) > thr) {
                    int32_t d = ABS(m[1] - prev1);
                    if (ABS(m[1] * 3 / 2) < d)
                        sh = (uint8_t)(sh + 1);
                    coarse = rodata_dco_gain_coarse_4340[cidx];
                    q = (int16_t)(q - ((int32_t)(coarse * (uint32_t)m[1] * 6u) >> (sh + 2)));
                }
            } else {
                if (ABS(m[0]) > thr)
                    i = (int16_t)(i - ((int32_t)((uint32_t)m[0] * 280u) >> fshift));
                if (ABS(m[1]) > thr)
                    q = (int16_t)(q - ((int32_t)((uint32_t)m[1] * 280u) >> fshift));
            }
            i = clamp_code(i);
            q = clamp_code(q);
            prev0 = m[0];
            prev1 = m[1];
            n++;
            if (n == iters)
                break;
        }
        if (slog)
            phy_printf("stage %d: CGAIN=%d FGAIN=%d, (%d,%d) %d; ", stage + 1, f.total, cidx, m[0], m[1],
                       iters);
        if (plog)
            phy_printf("\n");
        stage++;
        set += 2;
        if (stage == 2)
            break;
        thr = thr2;
    }
    if (slog)
        phy_printf("\n");
}
