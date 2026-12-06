/*
 * SPDX-FileCopyrightText: 2026 Bethany Long <bethanylong.x90@gmail.com>
 * SPDX-License-Identifier: Apache-2.0
 */
/* Written by a Claude subagent (writer batch 2) from the pinned ESP32-S3 retail disassembly
 * of libphy.a phy_hw_freq.o .text.get_rf_freq_init. */
#include <stdint.h>

extern uint8_t phy_param[] __attribute__((aligned(4)));   /* round 12: its real alignment, so 16/32-bit fields keep retail's access width */
extern void **g_phyFuns;
extern void set_rfpll_freq(uint32_t mode, uint32_t freq, int32_t offset, uint8_t *scratch);
extern void rfpll_set_freq(uint32_t freq, uint32_t mode, int32_t offset, uint8_t *scratch);
extern uint32_t read_pll_cap(void);
extern void wr_rf_freq_mem(uint32_t index, uint32_t *words);

#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
typedef void (*delay_fn)(uint32_t us);
typedef uint32_t (*i2c_read_fn)(uint32_t block, uint32_t host, uint32_t reg, uint32_t msb, uint32_t lsb);
typedef void (*i2c_write_fn)(uint32_t block, uint32_t host, uint32_t reg, uint32_t msb, uint32_t lsb,
                             uint32_t data);
typedef int32_t (*limit_fn)(int32_t value, int32_t hi, int32_t lo);

#define FREQ_FLAGS (*(uint32_t *)&phy_param[0x120])

void get_rf_freq_init(void)
{
    /* Mirrors the retail frame: words at sp+0, PLL scratch at sp+12, cap at sp+32, slope at sp+36,
     * loop base at sp+40 and loop count at sp+44. */
    struct {
        uint32_t words[3];
        uint8_t scratch[20];
        uint32_t cap_lo;
        int32_t slope;
        uint32_t base;
        uint32_t count;
    } f;
    uint32_t reg;
    uint32_t i;
    int32_t acc;

    if (FREQ_FLAGS & 32)
        return;

    SLOT(0x20c, delay_fn)(200);
    SLOT(0x198, i2c_write_fn)(98, 1, 2, 7, 7, 0);
    set_rfpll_freq(phy_param[243], 0x985, 0, f.scratch);
    reg = SLOT(0x194, i2c_read_fn)(98, 1, 6, 3, 0);
    SLOT(0x198, i2c_write_fn)(98, 1, 2, 3, 0, reg);
    SLOT(0x198, i2c_write_fn)(98, 1, 2, 7, 7, 1);
    set_rfpll_freq(phy_param[243], 0x960, 0, f.scratch);
    f.cap_lo = read_pll_cap();
    set_rfpll_freq(phy_param[243], 0x9a0, 0, f.scratch);
    f.slope = (int16_t)read_pll_cap() - (int16_t)f.cap_lo;

    acc = 0;
    for (i = 0; i != 85; i++) {
        int32_t cap;

        f.base = 0x960;
        f.count = 85;
        rfpll_set_freq(i + 0x960, phy_param[243], 0, f.scratch);
        cap = SLOT(40, limit_fn)((int16_t)(f.cap_lo + acc / 64), 0x1ff, 0);
        f.words[0] = ((uint32_t)(uint8_t)((((int16_t)cap >> 8) << 4) | reg | 0x80) << 8) | (uint8_t)cap;
        f.words[2] = 0;
        f.words[1] = ((uint32_t)f.scratch[0] << 16) | ((uint32_t)f.scratch[1] << 8) | f.scratch[2];
        wr_rf_freq_mem(i, f.words);
        acc += f.slope;
    }

    FREQ_FLAGS |= 32;
    *(uint16_t *)&phy_param[226] = 0;
}
