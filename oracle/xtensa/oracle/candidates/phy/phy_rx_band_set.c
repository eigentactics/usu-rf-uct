/* Written by a Claude subagent (writer batch 4) from the pinned ESP32-S3 retail disassembly
 * of libphy.a phy_api.o .text.phy_rx_band_set. */
#include <stdint.h>

extern uint8_t phy_param[];
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
typedef void (*i2c_fn)(uint32_t, uint32_t, uint32_t, uint32_t);
typedef uint32_t (*conv_fn)(uint32_t, uint32_t, uint32_t);

/* band 0 writes register 103, fields 4 and 5, with the stored byte phy_param[359]; otherwise the value is
 * rescaled by 19 / min(arg1, 19) through slot 0x28 first.  Returns the byte written (0 for band 0). */
uint32_t phy_rx_band_set(uint32_t a0, uint32_t a1)
{
    uint8_t band = (uint8_t)a0;
    uint8_t div = (uint8_t)a1;
    int32_t base;
    uint8_t v;

    if (band == 0) {
        SLOT(0x190, i2c_fn)(103, band, 4, phy_param[359]);
        SLOT(0x190, i2c_fn)(103, band, 5, phy_param[359]);
        return band;
    }
    base = phy_param[359] + 8;
    if (div > 19)
        div = 19;
    v = (uint8_t)SLOT(0x28, conv_fn)((uint16_t)(base * 19 / (int32_t)div - 8), 60, 2);
    SLOT(0x190, i2c_fn)(103, 0, 4, v);
    SLOT(0x190, i2c_fn)(103, 0, 5, v);
    return v;
}
