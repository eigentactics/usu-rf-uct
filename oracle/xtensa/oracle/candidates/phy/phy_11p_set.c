/* Written by a Claude subagent (writer batch 7) from the pinned ESP32-S3 retail disassembly of
 * phy_11p_set (libphy.a phy_feature.o). */
#include <stdint.h>

#define REG(a) (*(volatile uint32_t *)(a))
extern uint8_t phy_param[];
extern void **g_phyFuns;
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])
typedef void (*i2c_write_fn)(uint32_t block, uint32_t host, uint32_t reg, uint32_t data);
#define I2C_WRITE(reg, data) SLOT(0x190, i2c_write_fn)(103, 0, (reg), (data))

void phy_11p_set(uint32_t enable, uint32_t mode)
{
    uint8_t en = (uint8_t)enable;
    uint8_t md = (uint8_t)mode;
    uint8_t *param = phy_param + 0x100;

    phy_param[239] = en;
    phy_param[240] = md;
    if (en != 0) {
        int32_t divisor = md == 0 ? 100 : 50;
        uint32_t field = md != 0 ? 5 : 4;
        int32_t value;

        REG(0x6002600c) = (REG(0x6002600c) & 0xffffffe3) | (field << 2);
        REG(0x6001c030) &= 0xffffffdf;
        value = (int32_t)((param[102] + 56) * 103) / divisor - 8;
        if (value > 63) {
            value = 63;
        }
        I2C_WRITE(4, value);
        I2C_WRITE(5, value);
        I2C_WRITE(12, value);
        I2C_WRITE(13, value);
        I2C_WRITE(6, value);
        I2C_WRITE(7, value);
        I2C_WRITE(14, value);
        I2C_WRITE(15, value);
    } else {
        REG(0x6002600c) &= 0xffffffe3;
        REG(0x6001c030) |= 0x20;
        I2C_WRITE(4, param[103]);
        I2C_WRITE(5, param[103]);
        I2C_WRITE(12, param[103]);
        I2C_WRITE(13, param[103]);
        I2C_WRITE(6, param[104]);
        I2C_WRITE(7, param[104]);
        I2C_WRITE(14, param[104]);
        I2C_WRITE(15, param[104]);
    }
}
