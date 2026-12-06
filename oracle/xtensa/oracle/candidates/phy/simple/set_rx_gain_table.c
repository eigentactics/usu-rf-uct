/* Simplified from candidates/phy/set_rx_gain_table.c (eeba3971c): frame-layout workarounds removed: the frame struct
 * (two gain tables and six constant tables in retail frame order, two volatile pointer words); every table is its
 * own local array and pointers are passed directly.  phy_param[241] = t1[idx - 1] is in range only for gain_arg 0..8. */
/* Written by a Claude subagent (writer batch 4) from the pinned ESP32-S3 retail disassembly
 * of libphy.a phy_rx_gain.o .text.set_rx_gain_table. */
#include <stdint.h>
#include <stddef.h>

extern uint8_t phy_param[] __attribute__((aligned(4)));
extern uint8_t rodata[]; /* the retail body's 88-byte .rodata: the six gain tables it copies */
extern void *memcpy(void *dst, const void *src, size_t n);

extern uint32_t gen_rx_gain_table(uint8_t *out, uint32_t n, uint8_t *t0, uint8_t *t1, uint8_t *t2, uint32_t m,
                                  uint32_t flag);
extern void set_rf_freq_offset(uint32_t mode, uint32_t freq, uint32_t zero);
extern void set_rx_gain_param(uint32_t arg0, uint32_t arg1, uint32_t arg2, uint32_t arg3, uint32_t arg4,
                              uint32_t arg5);
extern uint32_t wr_rx_gain_mem(uint32_t band, uint32_t zero, uint8_t *table, uint8_t *dc0, uint8_t *dc1,
                               uint8_t *dc2, uint32_t n, uint8_t *gains);

#define REG32(addr) (*(volatile uint32_t *)(addr))
#define CAL_FLAGS (*(uint32_t *)(phy_param + 0x120))
#define MAX_GAIN_HT (phy_param[0x1f5])
#define MAX_GAIN_LT (phy_param[0x1f6])


static uint32_t splat(uint32_t v)
{
    return (v << 24) | (v << 16) | v | (v << 8);
}

void set_rx_gain_table(uint32_t freq_arg, uint32_t gain_arg)
{
    uint8_t gain_ht[200], gain_lt[200];
    uint8_t t1[9], t2[9], t3[15], t4[15], t5[15], t6[15];
    uint8_t idx;
    uint16_t freq;
    uint32_t r;
    uint8_t lt;

    memcpy(t1, rodata + 0x19, 9);
    memcpy(t2, rodata + 0x22, 9);
    memcpy(t3, rodata + 0x0a, 15);
    memcpy(t4, rodata + 0x2b, 15);
    memcpy(t5, rodata + 0x3a, 15);
    memcpy(t6, rodata + 0x49, 15);
    idx = (uint8_t)(9 - (uint8_t)gain_arg);
    phy_param[241] = t1[idx - 1];
    freq = (uint16_t)freq_arg;

    if ((CAL_FLAGS & 0x200) == 0) {
        r = gen_rx_gain_table(gain_ht, 22, t2, t4, t6, 9, 0);
        MAX_GAIN_HT = r > 76 ? 76 : (uint8_t)r;
        r = gen_rx_gain_table(gain_lt, 25, t1, t3, t5, 9, 0);
        MAX_GAIN_LT = r > 82 ? 82 : (uint8_t)r;
        set_rf_freq_offset(phy_param[243], freq, 0);
        set_rx_gain_param(1, (uint32_t)(phy_param + 0x120), (uint32_t)t2, (uint8_t)(MAX_GAIN_HT + 1),
                          (uint32_t)gain_ht, 9);
        set_rf_freq_offset(phy_param[243], freq, 0);
        set_rx_gain_param(0, (uint32_t)(phy_param + 0x120), (uint32_t)t1, (uint8_t)(MAX_GAIN_LT + 1),
                          (uint32_t)gain_lt, idx);
        wr_rx_gain_mem(1, 0, t2, phy_param + 0x248, phy_param + 0x290, phy_param + 0x210,
                       (uint8_t)(MAX_GAIN_HT + 1), gain_ht);
        wr_rx_gain_mem(0, 0, t1, phy_param + 0x26c, phy_param + 0x290, phy_param + 0x210,
                       (uint8_t)(MAX_GAIN_LT + 1), gain_lt);
        CAL_FLAGS |= 0x200;
    }

    REG32(0x6001c02c) = (REG32(0x6001c02c) & 0xffff80ff) | ((uint32_t)(MAX_GAIN_LT & 0x7f) << 8);
    lt = MAX_GAIN_LT;
    REG32(0x6001c13c) = (REG32(0x6001c13c) & 0xfe03ffff) | ((uint32_t)(lt < 76 ? lt : 76) << 18);
    REG32(0x6001c0d0) = (REG32(0x6001c0d0) & 0xfe01ffff) | 0x00a60000;
    REG32(0x60011848) = (REG32(0x60011848) & 0xff00ffff) | 0x00530000;
    REG32(0x6001c0a4) = (REG32(0x6001c0a4) & 0xffc07fff) | ((uint32_t)(MAX_GAIN_HT & 0x7f) << 15);
    REG32(0x6000607c) |= 0x800;
    REG32(0x6000607c) |= 0x1000;
    REG32(0x6000607c) |= 0x08000000;
    REG32(0x6000607c) |= 0x10000000;
    if (phy_param[0x2da] != 0) {
        *(uint32_t *)(phy_param + 212) = splat((uint32_t)lt - 5);
        *(uint32_t *)(phy_param + 0x2dc) = splat((uint32_t)MAX_GAIN_HT - 5);
    }
}
