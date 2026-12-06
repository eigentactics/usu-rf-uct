/* Written by a Claude subagent (writer batch 4) from the pinned ESP32-S3 retail disassembly
 * of libphy.a phy_i2c.o .iram1 (ram_set_txcap_reg). */
#include <stdint.h>

extern uint8_t phy_param[];
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
typedef void (*i2c_mask_fn)(uint32_t, uint32_t, uint32_t, uint32_t, uint32_t, uint32_t);
typedef void (*i2c_fn)(uint32_t, uint32_t, uint32_t, uint32_t);

/* table_addr points at a 3x3 byte table (column i = bytes i, i+3, i+6); phy_param[717] set selects the
 * override copy at phy_param + 0x2ce (3 bytes per column) instead.  The setting picks row 0 (<4),
 * 1 (<=8) or 2.  The three chosen bytes go to I2C register 107 and are cached in phy_param[189..190]. */
uint32_t ram_set_txcap_reg(uint32_t table_addr, uint32_t setting)
{
    const uint8_t *table = (const uint8_t *)table_addr;
    const uint8_t *over = phy_param + 0x2ce;
    uint8_t sel = (uint8_t)setting;
    uint8_t use_over = phy_param[717];
    uint8_t tmp[3];
    uint8_t out[3];
    uint32_t i, idx;
    uint8_t hi;

    for (i = 0; i < 3; i++) {
        tmp[0] = table[i];
        tmp[1] = table[i + 3];
        tmp[2] = table[i + 6];
        if (use_over != 0) {
            tmp[0] = over[0];
            tmp[1] = over[1];
            tmp[2] = over[2];
        }
        if (sel < 4)
            idx = 0;
        else if (sel <= 8)
            idx = 1;
        else
            idx = 2;
        out[i] = tmp[idx];
        over += 3;
    }
    SLOT(0x198, i2c_mask_fn)(107, 0, 1, 3, 0, out[0]);
    hi = (uint8_t)(((int8_t)out[2] << 4) | out[1]);
    SLOT(0x190, i2c_fn)(107, 0, 2, hi);
    phy_param[189] = (phy_param[189] & 0xf0) | out[0];
    phy_param[190] = hi;
    return hi;
}
