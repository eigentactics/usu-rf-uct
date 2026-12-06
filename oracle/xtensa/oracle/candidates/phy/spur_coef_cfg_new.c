/* Written by a Claude subagent (writer batch 4) from the pinned ESP32-S3 retail disassembly
 * of libphy.a phy_rx_cal.o .text.spur_coef_cfg_new. */
#include <stdint.h>

extern uint8_t phy_param[];
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
#define REG32(addr) (*(volatile uint32_t *)(addr))

typedef int32_t (*freq_fn)(int32_t);
typedef int32_t (*spur_fn)(int32_t, uint32_t, uint32_t, uint32_t);
typedef void (*coef_fn)(uint32_t, int32_t);

/* The retail body also reads one byte from the caller's first stack argument word (a6 here). */
uint32_t spur_coef_cfg_new(uint32_t a0, uint32_t a1, uint32_t a2, uint32_t a3, uint32_t a4, uint32_t a5,
                           uint32_t a6)
{
    int32_t chan = (int8_t)(uint8_t)a0;
    int32_t ht40 = (int8_t)a1;
    uint8_t force = (uint8_t)a2;
    uint8_t sel = (uint8_t)a3;
    uint16_t spur_mask = (uint16_t)a4;
    uint16_t spur_freq = (uint16_t)a5;
    uint8_t spur_flag = (uint8_t)a6;
    uint32_t bw = ht40 >= 2 ? 20 : 10;
    uint32_t span;
    int32_t freq, r, val, div;
    uint32_t reg;

    freq = SLOT(0x1d4, freq_fn)(chan);
    if (sel == 0)
        span = 40;
    else if (sel == 1)
        span = 26;
    else
        span = sel == 2 ? 24 : 40;

    if (force != 0 || (phy_param[0x2a6] != 0 && phy_param[0x2d7] > 10)) {
        r = SLOT(0x50, spur_fn)(freq, bw, phy_param[0x2a6] == 0 ? span : 48, 1);
        SLOT(0x4c, coef_fn)(0, (int32_t)((uint32_t)r << 10) / 100);
    } else {
        REG32(0x6001d014) &= 0xffffdfff;
    }

    if (spur_mask != 0) {
        uint32_t en = (uint32_t)spur_mask >> 14;
        uint32_t bit = ((uint32_t)spur_mask >> ((uint32_t)(chan - 1) & 31)) & 0xff;

        r = SLOT(0x50, spur_fn)(freq, bw, spur_freq, spur_flag);
        val = 0;
        if (r != 0 && ((en & bit) & 1))
            val = (int32_t)((uint32_t)r << 10) / 100;
        SLOT(0x4c, coef_fn)(1, val);
    } else {
        REG32(0x6001d018) &= 0xffffdfff;
    }

    div = 80 << ((REG32(0x6001cc48) >> 24) & 0x1f);
    reg = REG32(0x6001cc48) & 0xff000000;
    REG32(0x6001cc48) = ((uint32_t)(div / freq) & 0x00ffffff) | reg;
    return reg;
}
