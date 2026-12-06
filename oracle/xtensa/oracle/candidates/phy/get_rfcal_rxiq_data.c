/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* Written by a Claude subagent (writer batch 1, 2026-12-05) from the pinned ESP32-S3 retail
 * disassembly of libphy.a phy_rx_cal.o .text.get_rfcal_rxiq_data. */
#include <stdint.h>

extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
#define ABS SLOT(0xec, int32_t (*)(int32_t))

extern void rfcal_rxiq(uint32_t mode, int32_t a1, uint32_t a2, int8_t *out, uint32_t print);
extern int phy_printf(const char *fmt, ...);

/* Run the RX IQ calibration up to four times.  Two consecutive results that agree within 1 on
 * both I and Q are averaged; otherwise the four results are averaged.  Returns the clamped
 * (+-31) 6-bit I and Q codes packed as (I << 6) | Q. */
uint32_t get_rfcal_rxiq_data(uint32_t a0, uint32_t a1, uint32_t a2, uint32_t a3, uint32_t a4)
{
    int16_t arg = (int16_t)a0;
    uint8_t sel = (uint8_t)a1;
    uint8_t print = (uint8_t)a2;
    /* Retail keeps the result buffer at sp+0 with the sign-extended argument and the selector
     * spilled directly after it (sp+16, sp+20); the frame below reproduces that memory. */
    struct {
        int8_t buf[16];
        int32_t arg;
        uint32_t sel;
    } f;
    int8_t *buf = f.buf;
    int16_t sum_i = 0, sum_q = 0;
    uint8_t prev_i = 0, prev_q = 0;
    uint8_t ri, rq;
    uint32_t n = 0;
    int32_t ci, cq;

    (void)a3;
    (void)a4;
    f.sel = sel;
    f.arg = arg;
    for (;;) {
        rfcal_rxiq(14, f.arg, f.sel, buf, print);
        if (print)
            phy_printf("%d_%d_%d\n", n, (int32_t)buf[0], (int32_t)buf[1]);
        if (n != 0) {
            if (ABS((int32_t)(int8_t)prev_i - (int32_t)buf[0]) < 2 &&
                ABS((int32_t)(int8_t)prev_q - (int32_t)buf[1]) < 2) {
                ri = (uint8_t)(((int32_t)buf[0] + (int8_t)prev_i + 1) >> 1);
                rq = (uint8_t)(((int32_t)buf[1] + (int8_t)prev_q + 1) >> 1);
                break;
            }
        }
        prev_i = (uint8_t)buf[0];
        n++;
        sum_i = (int16_t)((int8_t)prev_i + sum_i);
        prev_q = (uint8_t)buf[1];
        sum_q = (int16_t)((int8_t)prev_q + sum_q);
        if (n == 4) {
            ri = (uint8_t)(((int32_t)sum_i + 2) >> 2);
            rq = (uint8_t)(((int32_t)sum_q + 2) >> 2);
            break;
        }
    }

    ci = (int8_t)ri;
    if (ci < -31)
        ci = -31;
    if (ci > 31)
        ci = 31;
    cq = (int8_t)rq;
    if (cq < -31)
        cq = -31;
    if (cq > 31)
        cq = 31;
    return (((uint32_t)ci & 0x3f) << 6) | ((uint32_t)cq & 0x3f);
}
