/* Written by a Claude subagent (writer batch 5) from the ESP32-S3 retail disassembly of
 * libphy.a .text.phy_i2c_init2. */
#include <stdint.h>

extern void **g_phyFuns;
extern uint8_t phy_param[];
#define SLOT(off, type) ((type)g_phyFuns[(off) / 4])

typedef void (*i2c_write_fn)(uint32_t block, uint32_t host, uint32_t reg, uint32_t data);
typedef void (*i2c_write_mask_fn)(uint32_t block, uint32_t host, uint32_t reg, uint32_t msb,
                                  uint32_t lsb, uint32_t data);

#define I2C_WRITE(block, host, reg, data) SLOT(0x190, i2c_write_fn)((block), (host), (reg), (data))

void phy_i2c_init2(void)
{
    uint32_t v;

    I2C_WRITE(103, 0, 36, 72);
    I2C_WRITE(103, 0, 40, 72);
    I2C_WRITE(103, 0, 37, 8);
    I2C_WRITE(103, 0, 41, 8);
    I2C_WRITE(103, 0, 44, 136);
    I2C_WRITE(103, 0, 48, 136);
    I2C_WRITE(103, 0, 45, 136);
    I2C_WRITE(103, 0, 49, 136);
    I2C_WRITE(103, 0, 52, 17);
    I2C_WRITE(103, 0, 53, 17);
    I2C_WRITE(103, 0, 54, 0);
    I2C_WRITE(103, 0, 55, 0);

    {
        uint32_t d = phy_param[0x167];
        v = phy_param[0x16d];
        I2C_WRITE(103, 0, 4, d);
    }
    I2C_WRITE(103, 0, 5, phy_param[0x167]);
    v = (uint16_t)(v - 10);
    if (v < 5) {
        v = 5;
    }
    I2C_WRITE(103, 0, 12, phy_param[0x168]);
    I2C_WRITE(103, 0, 13, phy_param[0x168]);
    I2C_WRITE(103, 0, 6, phy_param[0x169]);
    I2C_WRITE(103, 0, 7, phy_param[0x169]);
    I2C_WRITE(103, 0, 14, phy_param[0x16a]);
    I2C_WRITE(103, 0, 15, phy_param[0x16a]);
    I2C_WRITE(103, 0, 20, phy_param[0x16b]);
    I2C_WRITE(103, 0, 21, phy_param[0x16b]);
    I2C_WRITE(103, 0, 28, phy_param[0x16d]);
    I2C_WRITE(103, 0, 29, (uint8_t)v);
    I2C_WRITE(103, 0, 22, phy_param[0x16c]);
    I2C_WRITE(103, 0, 23, phy_param[0x16c]);
    I2C_WRITE(103, 0, 30, phy_param[0x16e]);
    I2C_WRITE(103, 0, 31, phy_param[0x16e]);
    I2C_WRITE(103, 0, 56, 255);
    SLOT(0x198, i2c_write_mask_fn)(103, 0, 2, 3, 2, 1);
    I2C_WRITE(98, 1, 0, 168);
    I2C_WRITE(98, 1, 11, 72);
    I2C_WRITE(98, 1, 2, 136);
}
